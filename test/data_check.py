#!/usr/bin/env python3
"""Runs the "Data traps found so far" list in docs/data-traps.md against every state's data, so each check is made every time,
not only the newest ones. Each trap that can be checked by a program is a check here; the rest print what a person
should look at. Add a check here whenever a new trap goes on the list.

FAIL: a trap is present (exit status 1). LOOK: numbers or examples to read over (official totals, odd wording).
Usage: python3 test/data_check.py [--jobs N] [state ...]   (default: every state with data)
--jobs N: N states at a time, each in its own process, printed in the same order (the daily check: one at a time took
40 to 50 minutes). On a computer short of memory, keep N small.
"""
import collections, glob, importlib, json, os, re, sys, unicodedata
from datetime import date, timedelta

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, HERE)
STATES = [s for s in ("ak", "al", "ar", "az", "ca", "co", "ct", "dc", "de", "ga", "hi", "ia", "id", "il", "in", "ks", "ky", "la", "ma", "md", "me", "mi", "mn", "mo", "ms", "mt", "nc", "nd", "ne", "nh", "nj", "nm", "nv", "oh", "ok", "or", "pa", "ri", "sc", "sd", "tn", "tx", "ut", "va", "vt", "wa", "wi", "wv", "wy", "us", "nyc", "chi", "sea", "mke") if os.path.isdir(os.path.join(HERE, "data", s))
          and not os.path.exists(os.path.join(HERE, "data", s, "incomplete"))] + \
    (["ny"] if glob.glob(os.path.join(HERE, "data", "bills_*.json*")) else [])  # New York's data is in data/ itself
fails = []
# Contact fields a state's allowed sources don't have (see its NOTES.md): New Hampshire's member list leaves 142
# representatives without a phone; Florida's members' phones come from their pages, read over several runs. (Illinois's
# emails come from Open States, Ohio's phones from its members' pages and Hawaii's from the Public Access Room's
# directory, all since 2026-11-22.)
CONTACT_GAPS = {"nh": ("phone",), "fl": ("phone",)}
# Sessions whose source has no law numbers at all (LOOK, not FAIL, in the chapters comparison), each with its reason in
# the state's NOTES.md: Arizona 2023-24 comes from Open States, whose records carry no chapter (2025 on: apps.azleg.gov).
CHAPTER_GAPS = {}  # (Arizona's 2023-24 until 2026-11-30: now from apps.azleg.gov's bill lists, fetch_azleg.py's chapter_lists())
# Each legislature's seats (states/legislatures.json), to check votes against the size of their house.
LEGISLATURES = json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"]
# The topics every state uses, with the same names, so states can be compared ("Shared conventions" in CLAUDE.md; the traps in docs/data-traps.md).
TOPICS = {"ag": "Agriculture and natural resources", "biz": "Business and consumers", "const": "Constitutional amendments",
          "edu": "Education", "env": "Environment and energy", "gov": "Elections and government",
          "health": "Health", "housing": "Housing", "human": "Social services",
          "labor": "Jobs and workers", "local": "Local government", "safety": "Public safety and courts",
          "tax": "Taxes", "transp": "Transportation"}
# Whether a vote carried: its result where the converter gives one (vote[7], "P"/"F", "RP"/"RF" for a motion to
# reconsider: a California committee's 8-0 with 11 not voting failed), else more ayes than noes (tracker.html's voteCarried()).
carried = lambda v: v[7].endswith("P") if len(v) > 7 and v[7] else v[4] > v[5]


def say(state, kind, msg):
    print(f"  {kind:4} {msg}")
    if kind == "FAIL":
        fails.append(f"{state}: {msg}")


def ballot_row(res, r):
    """The page's b.ballotResult for a record (build_data.py's ballot_results() and ballot_of(), kept alike): an entry of
    states/<st>/ballot_results.json, else the record's own offBallot."""
    if res and res.get("source"):
        k = res.get("result")
        if k in ("approved", "rejected"):
            return [k, res.get("yes"), res.get("election", ""), res.get("words", ""), res.get("challenge", "")]
        if k in ("removed", "withdrawn") and res.get("date"):
            return [k, None, res["date"], res.get("words", "")]
        if k == "scheduled" and res.get("election"):
            return [k, None, res["election"]]
    off = r.get("offBallot")
    return [off[0], None, off[1]] + list(off[2:3]) if off else None


def wording(state, loaded):
    """The page's own wording of each bill's history (the reset, floor and law lines, committee votes) against the record:
    test/wording_check.js runs tracker.html's code on each session's bills as the page sees them."""
    import subprocess
    from stages import has_signature, unsigned
    profile = open(os.path.join(HERE, "states", state, "profile.js"), encoding="utf-8").read()
    day = lambda d: str(d or "")[:10]
    # Each record's versions in later sessions, from their own "prev" links (as build_data.py's cross-session links):
    # wording_check.js reads them for constitutional amendments' first passages (billfacts.js's lapsedOf()).
    later = collections.defaultdict(list)
    stage_of = {(s2, n): r2["stage"] for s2, recs2 in loaded.items() for r2 in recs2
                for n in list(r2["nums"]) + list(r2.get("base") or [])}
    for s2, recs2 in loaded.items():
        for r2 in recs2:
            for ps, pp in r2.get("prev") or []:
                later[(ps, pp)].append([s2, " / ".join(r2["nums"]), r2["stage"]])
    # Voter results entered by hand (states/<st>/ballot_results.json): wording_check.js compares the election year the
    # page would predict without them (billfacts.js's ballotLine()) with the result's (2026-11-28: NY A1283 of 2023,
    # passed again in January 2023, was put on the November 2024 ballot by the Legislature, not 2023's).
    try:
        results = json.load(open(os.path.join(HERE, "states", state, "ballot_results.json")))
    except (OSError, ValueError):
        results = {}
    for s, recs in loaded.items():
        bills = []
        for r in recs:
            res = next((v for n in r["nums"] for k, v in results.items()
                        if k in (f"{s}:{n}", f"{s}:{re.sub(r'(?<=\d)[A-Z]$', '', n)}")), None)
            kd = [r.get("first")] + list(r.get("keyDates") or [])
            # (As tracker.html's decode() reads them: intro, floor, passS, passA, died, deliv, signed, vetoed.)
            k = lambda i: [x for x in (kd[i] or "").split(";") if x] if i < len(kd) and kd[i] else []
            last = lambda i: day(k(i)[-1]) if k(i) else None
            bills.append({"n": r["nums"], "stage": r["stage"],
                          "dates": {"intro": day(kd[0]), "floor": last(1), "died": last(4), "passSAll": [day(x) for x in k(2)], "passAAll": [day(x) for x in k(3)],
                                    "deliv": last(5), "signed": last(6), "vetoed": last(7)},
                          "vers": [{"p": v["p"], "actions": [[day(a[0]), a[1]] for a in v["actions"]]} for v in r["vers"]],
                          "votes": [[v[0], v[1], v[2], day(v[3]), v[4], v[5], v[7] if len(v) > 7 else ""] for v in r.get("votes") or []],
                          # (stages.py's reading of a law's history, for the governor's page's past sessions: compared there)
                          **({"sig": [has_signature(r), unsigned(r)]} if r["stage"] == 5 else {}),
                          # (A constitutional amendment that passed both houses: what decides whether it's a first passage, and
                          # whether the next Legislature passed it again or let it die.)
                          **({"topics": r["topics"], "title": r["title"], "summary": r.get("summary") or "",
                              "lapsed": bool(r.get("lapsed")), "passedAgain": bool(r.get("passedAgain")),
                              "earlier": [[ps, pp, stage_of[(ps, pp)]] for ps, pp in r.get("prev") or [] if (ps, pp) in stage_of],
                              "later": sorted({tuple(e) for n in dict.fromkeys(list(r["nums"]) + list(r.get("base") or []))
                                                              for e in map(tuple, later.get((s, n), []))})}
                             if r["stage"] == 3 and ("const" in (r.get("topics") or []) or r.get("ballot")) else {}),
                          **({"ballot": True} if r.get("ballot") else {}),
                          **({"resultDay": res.get("election", "")} if res and res.get("result") in ("approved", "rejected") else {}),
                          **({"ballotResult": row} if (row := ballot_row(res, r)) else {})})
        run = subprocess.run(["node", os.path.join(HERE, "test", "wording_check.js")], capture_output=True, text=True,
                             input=json.dumps({"profile": profile, "session": s, "current": s == max(loaded), "bills": bills}))
        if run.returncode:
            say(state, "FAIL", f"{s}: test/wording_check.js failed: {run.stderr.strip()[-400:]}")
            continue
        out = json.loads(run.stdout)
        for m in out["fails"]:
            say(state, "FAIL", f"wording: {m}")
        for m in out["looks"]:
            say(state, "LOOK", f"wording: {m}")


# A clerk's test entry, not a bill (the same pattern as build_data.py's TEST_TITLE).
TITLE_ABBR = re.compile(r"\b(?:Inc|Co|Corp|Ltd|Jr|Sr|St|No|Nos|etc|al|Dist|Mt|Ft|Dr|Assn|Dept|U\.S|D\.C|[A-Z])\.$")
RECONSIDER_FAIL = re.compile(r"RECONSIDER[^|]*(?:PREVAIL|\bRECONSIDERED\b)[^|]*\|(?:[^|]*\|)*?[^|]*(?:PASSAGE TO BE (?:ENGROSSED|ENACTED)[^|.]*FAILED|FAILED (?:FINAL )?PASSAGE)", re.I)
TITLE_SENTENCE =re.compile(r"(?:To|A bill|An act|Reserved for)\b", re.I)
TEST_TITLE = re.compile(r"\s*(?:just a )?test(?:\s+(?:test|bill|[A-Z]{1,4} ?\d+|\d+))*\s*", re.I)


def check_refiled(state, loaded):
    """Filed again (refiled.py, 2026-12-07): each session's bills that died and were introduced again in the next under a
    new number, as build_data.py's refiled_links() finds them from the converter's links. LOOK: the counts, with what was
    left out; FAIL: a bill filed again as itself (the same number in the next year's session: a carry-over taken as a new
    bill) or as a law of an earlier session."""
    import refiled as RF
    index = {s: {} for s in loaded}
    for s, recs in loaded.items():
        for i, r in enumerate(recs):
            for n in r["nums"]:
                index[s].setdefault(n, i)
                index[s].setdefault(RF.base(n), i)
    links = {s: collections.defaultdict(set) for s in loaded}
    for s, recs in loaded.items():
        for i, r in enumerate(recs):
            for ps, pp in r.get("prev") or ():
                if ps in loaded and pp in index[ps]:
                    links[ps][index[ps][pp]].add((s, i))
    hops, why = RF.one_hop(loaded, links)
    if not hops:
        say(state, "LOOK", "filed again: none (no session with a later one on the site yet)")
        return
    by = collections.Counter(s for s, _ in hops)
    say(state, "LOOK", f"filed again: {', '.join(f'{s}: {n} of {sum(1 for r in loaded[s] if r['stage'] != 5)}' for s, n in sorted(by.items()))} "
        f"(left out: {why['carried']} carried over, {why['several']} with several new versions, {why['unsure']} unsure; {why['found']} found by sponsor and title)")
    # (The emails' list, build_data.py's refiled_inputs(), keeps the last 55 days' by the new bill's filing date: New York's
    # prefiled bills, whose only action is dated the session's first day, were all left out, 2027-01-01.)
    undated = [loaded[t][j]["nums"][0] for t, j in hops.values() if not loaded[t][j].get("first") and
               not any(a[0] for v in loaded[t][j]["vers"] for a in v.get("actions") or [])]
    if undated:
        say(state, "FAIL", f"{len(undated)} bills filed again have no filing date, so the emails never say so, e.g. {undated[:3]}")
    bad = [(s, loaded[s][i]["nums"][0]) for (s, i), (t, j) in hops.items()
           if (t - s == 1 and {RF.base(n) for n in loaded[s][i]["nums"]} & {RF.base(n) for n in loaded[t][j]["nums"]}) or loaded[s][i]["stage"] == 5]
    if bad:
        say(state, "FAIL", f"{len(bad)} bills 'filed again' as themselves or after becoming law, e.g. {bad[:3]}")


def check_mass_failures(state, loaded):
    """FAIL: over 100 bills of a session "failing" on one day, their last step. A legislature filing what's left (Chicago's
    Clerk files the old term's matters as "Failed to Pass" at the new Council's first meetings, 617 in May 2023) isn't a
    vote: the converter should read it as the session ending (docs/data-traps.md)."""
    for s, recs in loaded.items():
        days = {}
        for r in recs:
            acts = (r.get("vers") or [{}])[0].get("actions") or []
            if acts and r.get("stage", 0) < 3 and re.match(r"(Failed|Defeated|Voted down|Lost)\b", acts[-1][1] or ""):
                days[acts[-1][0]] = days.get(acts[-1][0], 0) + 1
        big = sorted(((n, d) for d, n in days.items() if n > 100), reverse=True)
        if big:
            say(state, "FAIL", f"{s}: {big[0][0]} bills fail on {big[0][1]}, their last step (a filing at the session's end read as votes?)")


def check_places(state, P, loaded):
    """The places bills are only about ("Hide bills about other places"), filled as build_data.py fills them
    (states/places.py, from titles, where the converter gave none). FAIL: a place that isn't one of the state's counties;
    a session where most bills are about one place (North Carolina's "Contains Local Appropriations" once marked the
    budget local). LOOK: the share with places, samples to read, and local bills whose place isn't known (they stay)."""
    PL = importlib.import_module("states.places")
    counties = set(P.COUNTIES if state == "ny" else PL.table(state)[0]) | {"?"}
    rnd = __import__("random").Random(len(loaded))
    for s, recs in loaded.items():
        PL.fill(state, recs)
        tagged = [r for r in recs if r.get("places")]
        bad = [(r["nums"][0], p) for r in tagged for p in r["places"] if p not in counties]
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} places that aren't the state's counties, e.g. {bad[:4]}")
        local = sum(1 for r in recs if r.get("narrow") == "place" or r.get("places"))
        # (A profile's PLACE_SHARE where its records really are mostly about one place: Chicago's ordinances, alley
        # driveways, parking zones, special service areas and one property's tax break by the Clerk's own category.)
        if len(recs) >= 200 and local > getattr(P, "PLACE_SHARE", 0.5) * len(recs):
            say(state, "FAIL", f"{s}: {local} of {len(recs)} bills about one place (a local flag read too widely?)")
        unknown = sum(1 for r in recs if r.get("narrow") == "place" and not [p for p in r.get("places") or [] if p != "?"])
        if tagged or unknown:
            ex = "; ".join(f"{r['nums'][0]} {(r.get('title') or '')[:60]!r} -> {', '.join(r['places'][:3])}" for r in rnd.sample(tagged, min(3, len(tagged))))
            say(state, "LOOK", f"places: {s}: {len(tagged)} of {len(recs)} bills ({100 * len(tagged) / max(1, len(recs)):.1f}%) "
                f"about one or a few counties{f', {unknown} local bills with no county known (not hidden)' if unknown else ''}"
                f"{f'; e.g. {ex}' if ex else ''}")


# A fiscal note's headline in the panel's words (states/fiscal_common.py): one short line, a figure only with "about",
# never "$0" (no cost has its own words).
FISCAL_LINE = re.compile(r"(?:No (?:significant |net )?(?:cost|effect)|Minimal cost|Its cost|Its costs|Costs|Saves|Adds|Raises|"
                         r"Lowers|Appropriates)\b[^$]*(?:about \$[\d,.]+(?: million| billion)?\b.*)?")


def check_fiscal(state, loaded):
    """Fiscal notes (states/<st>/fiscal.py, 2026-12-03, notes/fiscal-notes-survey.md): LOOK, each session's bills with a
    linked note and with a headline; FAIL when the newest session with 200 bills or more links none though an earlier
    one linked 5% or more (a reader stopped finding them), when a headline isn't in the panel's words, or when a note's
    address isn't https."""
    if not os.path.exists(os.path.join(HERE, "states", state, "fiscal.py")):
        return
    F = importlib.import_module(f"states.{state}.fiscal")
    share = {}
    for s, recs in sorted(loaded.items()):
        try:
            fn = F.notes(s)
        except Exception as e:  # noqa: BLE001
            say(state, "FAIL", f"{s}: fiscal notes: notes() failed ({type(e).__name__}: {e})")
            continue
        mine = [next((fn[n] for n in r["nums"] if n in fn), None) for r in recs]
        linked = [f for f in mine if f]
        heads = [f["c"] for f in linked if f.get("c")]
        share[s] = (len(linked) / max(1, len(recs)), len(recs))
        say(state, "LOOK", f"{s}: fiscal notes: {len(linked)} of {len(recs)} bills linked ({100 * share[s][0]:.0f}%), "
                           f"{len(heads)} with a headline")
        odd = sorted({c for c in heads if not FISCAL_LINE.fullmatch(c) or "$0" in c or len(c) > 110})
        if odd:
            say(state, "FAIL", f"{s}: fiscal notes: {len(odd)} headlines not in the panel's words, e.g. {odd[:3]}")
        who = sorted({f["by"] for f in linked if not f.get("by") or re.search(r"\d{4}|Telephone", f["by"])})
        if who:  # (North Dakota's empty "Agency:" line, read as the telephone number under it, 2026-12-10)
            say(state, "FAIL", f"{s}: fiscal notes: written by something that isn't an office, e.g. {who[:2]}")
        bad = [f["u"] for f in linked if not str(f.get("u", "")).startswith("https://")]
        if bad:
            say(state, "FAIL", f"{s}: fiscal notes: {len(bad)} addresses not https, e.g. {bad[:2]}")
    if share:
        last = max(share)
        # (Not a session still to begin: Virginia's prefiled 2027 bills had no statement yet in December, the DPB writing
        # them 1-8 weeks after a bill is filed.)
        # (Nor a session's first weeks: North Dakota's, South Carolina's, Texas's and Washington's on January 1, 2027.)
        if (last < date.today().year or date.today() >= date(date.today().year, 2, 15)) and last <= date.today().year and share[last][1] >= 200 and share[last][0] == 0 and any(v[0] >= 0.05 for k, v in share.items() if k != last):
            say(state, "FAIL", f"{last}: fiscal notes: none linked, though earlier sessions had them (a reader stopped finding them?)")


def history_dates(r):
    """Every day a record's History can show a line for (tracker.html's historyBlock()): its last action, key dates (each
    ";"-joined list whole), its versions' steps and its votes, as (where, day)."""
    out = [("last action", r.get("last"))]
    out += [("key date", d) for x in r["keyDates"] for d in str(x or "").split(";")]
    out += [("step", d) for v in r["vers"] for d, *_ in v["actions"]]
    out += [("vote", v[3]) for v in (r.get("votes") or []) + (r.get("reports") or []) if len(v) > 3]
    return [(k, str(d)[:10]) for k, d in out if d]


def real_day(d):
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", d or ""):
        return False
    try:
        date.fromisoformat(d)
        return True
    except ValueError:
        return False


def check_history_dates(state, C, loaded):
    """No History line dated after the build day, and none that isn't a real day (2026-12-06: Utah's floor-debate videos of
    2025, sessionDate written day first in some files, "27/2/2025" read as 2025-27-02, which the page showed as Mar 2, 2027;
    the date check below compared strings and passed it). Its steps, key dates, votes and the recordings a converter's
    videos() names, each read as a date. A day's grace for time zones."""
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    for s, recs in sorted(loaded.items()):
        bad = collections.defaultdict(list)
        for r in recs:
            for where, d in history_dates(r):
                if not real_day(d):
                    bad[f"{where} not a date"].append((r["nums"][0], d))
                elif d > tomorrow:
                    bad[f"{where} after today"].append((r["nums"][0], d))
        try:
            vids = (C.videos(s) or {}) if hasattr(C, "videos") else {}
        except Exception as e:  # noqa: BLE001
            say(state, "LOOK", f"{s}: videos() failed ({type(e).__name__}: {e})")
            vids = {}
        # A floor debate's recording on a day with none of the bill's steps: a real day, but read wrong (Utah's "7/3/2025",
        # day first, read as July 3 for the debate of March 7: 23% of its 2025 floor videos fell on a day of the bill's).
        days = {}
        for r in recs:
            got = {d for _, d in history_dates(r)}
            for n in r["nums"]:
                days[re.sub(r"(?<=\d)[A-Z]$", "", n)] = days[n] = got
        floor = [0, 0, []]
        for k, es in vids.items():
            for e in es:
                d = str(e[0] or "")[:10]
                if not real_day(d):
                    bad["video not a date"].append((k, d))
                elif d > tomorrow:
                    bad["video after today"].append((k, d))
                elif re.search(r" floor$", str(e[1])) and k in days:
                    floor[0] += 1
                    if d in days[k]:
                        floor[1] += 1
                    elif len(floor[2]) < 4:
                        floor[2].append((k, d))
        for what, xs in sorted(bad.items()):
            say(state, "FAIL", f"{s}: {len(xs)} History lines ({what}) in {len({x[0] for x in xs})} bills, e.g. {xs[:4]}")
        if floor[0] >= 20 and floor[1] < 0.8 * floor[0]:
            say(state, "FAIL", f"{s}: only {floor[1]} of {floor[0]} floor debates' recordings are on a day with one of the "
                               f"bill's steps (a date misread?), e.g. {floor[2]}")
        elif floor[0]:
            say(state, "LOOK", f"{s}: {floor[1]} of {floor[0]} floor debates' recordings on a day with one of the bill's steps")


def committee_after_passage(r):
    """A record's committee approvals dated after its every passage in that house: [(house, committee day, last passage)].
    (Every passage, not the first, and in a record of several bills only a house every one of them passed: a record of two
    cross-filed bills holds both bills' votes, and a committee takes up the other bill after the first one passed there.)
    Not one after the other house passed it too (the bill came back: California's concurrence referrals, Pennsylvania's
    Rules committee) or after the passage was reset (New York's second year: a bill passed in the first goes back to
    committee)."""
    kd = lambda i: [d[:10] for d in str(r["keyDates"][i] or "").split(";") if d] if len(r["keyDates"]) > i else []
    passed, died = {"S": kd(1), "L": kd(2)}, kd(3)
    out = []
    for v in r.get("votes") or []:
        if v[1] != "C" or not carried(v) or v[0] not in ("S", "H", "A"):
            continue
        p, other, day = passed["S" if v[0] == "S" else "L"], passed["L" if v[0] == "S" else "S"], str(v[3])[:10]
        if p and len(p) >= len(r["vers"]) and day > max(p) and not (other and min(other) <= day) \
                and not any(max(p) <= d <= day for d in died):
            out.append((v[0], day, max(p)))
    return out


def check_named_committees(state, P, loaded):
    """Committees named mostly for the bills that got out (Chicago's 2019-23, 2026-12-22: "Referred" with no committee for
    498 of the 561 ordinances that died there, but a committee named for 1,213 of 1,413 that got out, so each committee's
    figures, which count only bills naming it, read 92% approved for one that approved about 71%). Per session with at
    least 100 bills that died at introduction and 100 that got further: FAIL when under half as many of the dead name a
    committee as of the others, unless the profile's COMM_UNNAMED leaves the session out of the committee figures (LOOK)."""
    skip = getattr(P, "COMM_UNNAMED", {}) or {}
    for s, recs in sorted(loaded.items()):
        dead = [r for r in recs if r["stage"] == 0]
        on = [r for r in recs if r["stage"] >= 1]
        if len(dead) < 100 or len(on) < 100:
            continue
        # (A bill that stopped before any committee is no trap: Wyoming's budget-session bills that failed their introduction
        # vote, Kentucky's left in the Committee on Committees, their last action on their first days. Only dead bills with
        # an action a month or more after their introduction count, as Chicago's did, filed "Failed to Pass" at the term's end.)
        def late(r):
            try:
                return (date.fromisoformat((r.get("last") or "")[:10]) - date.fromisoformat((r.get("first") or "")[:10])).days >= 30
            except ValueError:
                return True
        dead = [r for r in dead if r.get("firstComms") or late(r)]
        if len(dead) < 100:
            continue
        a, b = sum(bool(r.get("firstComms")) for r in dead) / len(dead), sum(bool(r.get("firstComms")) for r in on) / len(on)
        if b >= 0.5 and a < 0.5 * b:
            say(state, "LOOK" if s in skip else "FAIL", f"{s}: committees named for {100 * a:.0f}% of bills that died at "
                f"introduction but {100 * b:.0f}% of the others: each committee's odds read too high"
                f"{' (left out of the committee figures: COMM_UNNAMED)' if s in skip else ' (set COMM_UNNAMED in the profile, or fix the converter)'}")


def check_committee_order(state, loaded):
    """A committee approving a bill after the house it sits in passed it (2026-12-06: Maryland's HB 1296 of 2025 read
    "passed the House of Delegates Mar 9" then "Approved by the ... Committee Mar 14": the bill list dates readings by
    the legislative day, which ran eight days behind the calendar, and committee votes by the calendar). Counted for every
    state; FAIL above 1% of the session's records with a committee vote and at least 5, else LOOK (committee_after_passage()
    leaves out a bill that came back from the other house or whose passage was reset)."""
    for s, recs in sorted(loaded.items()):
        with_c = [r for r in recs if any(v[1] == "C" for v in r.get("votes") or [])]
        bad = [(r["nums"][0],) + x[0] for r in with_c for x in [committee_after_passage(r)] if x]
        if bad:
            share = len(bad) / len(with_c)
            say(state, "FAIL" if share > 0.01 and len(bad) >= 5 else "LOOK",
                f"{s}: {len(bad)} of {len(with_c)} bills with committee votes have a committee approval dated after their "
                f"passage in that house, e.g. {bad[:4]}")


def check_journals(state, loaded):
    """Floor roll calls read from the House and Senate Journals (states/<st>/journals.py: Utah since 2026-12-06, when its
    vote pages were barred by robots.txt): each session's checks() (names add up to the tally, every name has a seat, the
    Journal agrees with every vote page saved before, how many recorded floor votes name members)."""
    if not os.path.exists(os.path.join(HERE, "states", state, "journals.py")):
        return
    J = importlib.import_module(f"states.{state}.journals")
    # (Other states' journals.py, MI, MT, SC, TX, read journals their own way and check them elsewhere: no checks().)
    if not hasattr(J, "checks"):
        return
    for s in sorted(loaded):
        try:
            for kind, msg in J.checks(s):
                say(state, kind, msg)
        except Exception as e:  # noqa: BLE001
            say(state, "FAIL", f"{s}: journals: checks() failed ({type(e).__name__}: {e})")
def check_version_diffs(state, loaded):
    """"What changed since it was introduced" for the states compared word by word with states/version_common.py (Texas,
    Washington, New Jersey and Illinois, 2026-12-03 to 12-05; notes/version-diffs.md section 7): LOOK, each session's
    "version diffs: N bills with records, M of K amended bills read" (K: bills with a later version to compare; the first
    copy is read over several runs); FAIL when a record names no bill of its session, a step has no day or no line, the
    steps' days go backwards, or the legislature's account of an amendment has no label saying whose it is."""
    path = os.path.join(HERE, "states", state, "version_diffs.py")
    if not os.path.exists(path) or "version_common" not in open(path).read():
        return
    VD = importlib.import_module(f"states.{state}.version_diffs")
    from states import version_common as VC
    for s, recs in sorted(loaded.items()):
        p = VD.diffs_path(s)
        if not os.path.exists(p):
            continue
        saved = VC.load_gz(p, {})
        bills = saved.get("bills") or {}
        done, need = saved.get("read") or [len(saved.get("of") or {}), "?"]
        src = collections.Counter(r["all"].get("src", "?") for r in bills.values())
        say(state, "LOOK", f"{s}: version diffs: {len(bills)} bills with records, {done} of {need} amended bills read"
                           + ("" if saved.get("complete") else " (still reading)")
                           + (f"; top list from: {', '.join(f'{k} {v}' for k, v in sorted(src.items()))}" if src else ""))
        nums = {n for r in recs for n in r["nums"]}
        stray = sorted(b for b in bills if b not in nums)
        if stray:
            say(state, "FAIL", f"{s}: version diffs: {len(stray)} records name no bill of the session, e.g. {stray[:4]}")
        bad, back, unlabeled = [], [], []
        for b, r in bills.items():
            steps = r.get("steps") or []
            if not steps or any(not re.fullmatch(r"\d{4}-\d{2}-\d{2}", (x.get("d") or "")[:10]) or not x.get("l")
                                or not (x.get("s") or x.get("memo")) for x in steps):
                bad.append(b)
            days = [(x.get("d") or "")[:10] for x in steps]
            if days != sorted(days) or (r["all"].get("f") and days and days[0] < r["all"]["f"][:10]):
                back.append(b)
            if any(x.get("memo") and not x.get("mf") for x in steps):
                unlabeled.append(b)
        if bad:
            say(state, "FAIL", f"{s}: version diffs: {len(bad)} records with a step lacking a day or a line, e.g. {bad[:4]}")
        if back:
            say(state, "FAIL", f"{s}: version diffs: {len(back)} records whose versions' days go backwards (a day read from "
                               f"the wrong action?), e.g. {back[:4]}")
        if unlabeled:
            say(state, "FAIL", f"{s}: version diffs: {len(unlabeled)} records with an account of an amendment that doesn't "
                               f"say whose it is, e.g. {unlabeled[:4]}")


# The governor's day (2026-12-06, docs/data-traps.md): a law's date is the day the governor signed it (or let it become law,
# or the last house overrode the veto), not the day its line was entered, nor a later chapter, Act or filing line.
# Wisconsin ("Report approved by the Governor on 12-9-2025" in a line of 12-10), Oklahoma ("Approved by Governor
# 05/07/2026" on 05-11) and Michigan (the journal's day) write the governor's day in the line; Florida, Oregon, Alabama
# and Alaska took the law's day from its chapter or Act line. The converters read a line's own day with states/named_day.py.
# A signing line: the shared "SIGNED ..." (in capitals: Virginia's "Signed by President" is the Senate's), or wording
# that names the governor (or the Mayor, or the President of the United States).
SIGN_CAPS = re.compile(r"^SIGNED\b(?! BY (?:THE )?(?:SPEAKER|PRESIDENT OF|LIEUTENANT))|^SIGNED BY THE PRESIDENT$")
SIGN_WORDS = re.compile(r"^(?:signed|approved|enacted)(?: into law)? by (?:the )?(?:governor|mayor)\b|^governor (?:signed|approved)|"
                        r"governor approved bill|^(?:became|becomes|enacted|filed|law) (?:law )?(?:w/o|without) (?:the )?"
                        r"(?:(?:governor|mayor)'?s? )?signature|^signed into law", re.I)
VETO_LINE = re.compile(r"^(?:VETOED\b|vetoed by (?:the )?(?:governor|mayor)\b|pocket veto)", re.I)
# Bills read by hand against the official record (the 2026-12-06 site check): (state, session, bill) -> law day.
LAW_DAYS = {("wi", "2025", "AB271"): "2025-12-09", ("ok", "2025", "HB2035"): "2026-05-07", ("fl", "2026", "SB296"): "2026-05-22",
            ("fl", "2026", "HB589"): "2026-05-06", ("or", "2026", "HB4137"): "2026-03-31", ("mi", "2025", "SB596"): "2025-11-18",
            ("ak", "2025", "HB314"): "2026-06-19"}


def check_governor_days(state, loaded):
    named_day = importlib.import_module("states.named_day").named_day
    for s, recs in loaded.items():
        bad, vbad, ovr = [], [], []
        for r in recs:
            kd = r["keyDates"]
            acts = [(d, t) for v in r["vers"] for d, t in v["actions"] if d]
            law, veto = (kd[5] or "").split(";")[-1], (kd[6] or "").split(";")[-1]
            want = LAW_DAYS.get((state, str(s), r["nums"][0]))
            if want and law != want:
                bad.append(f"{r['nums'][0]} {law or 'no date'} (read by hand: {want})")
            elif r["stage"] == 5 and law:
                # The versions with a line that day (a record joining two bills that each became law: Virginia's
                # HB 1595 of 2023, re-enacted with the governor's changes on Apr 12, and its twin SB 882, signed Feb 27).
                mine = [v for v in r["vers"] if any(d == law for d, _ in v["actions"])] or r["vers"]
                days = {named_day(t, d) for v in mine for d, t in v["actions"] if d and (SIGN_CAPS.search(t) or SIGN_WORDS.search(t))}
                if days and law not in days:
                    bad.append(f"{r['nums'][0]} {law} (the governor's line: {', '.join(sorted(days))})")
                elif not days:
                    over = [d for d, t in acts if re.search(r"overrid|notwithstanding", t, re.I) and not re.search(
                        r"fail|sustain|took up|taken up|refer|receiv|posted|motion|consideration|items?\b|reconsider", t, re.I)]
                    # (Not a law the governor signed with items vetoed, dated by that; nor Montana's override by mail poll,
                    # dated when the poll closed.)
                    if over and law != max(over) and not any(re.search(r"line.item|items (?:in|of) it|by mail poll", t, re.I) for _, t in acts):
                        ovr.append(f"{r['nums'][0]} {law} (last override {max(over)})")
            if r["stage"] == 6 and veto:
                days = {named_day(t, d) for d, t in acts if VETO_LINE.search(t)}
                if days and veto not in days:
                    vbad.append(f"{r['nums'][0]} {veto} (the veto's line: {', '.join(sorted(days))})")
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} laws dated other than the governor's day their record names, e.g. {bad[:3]}")
        if vbad:
            say(state, "FAIL", f"{s}: {len(vbad)} vetoes dated other than the day their record names, e.g. {vbad[:3]}")
        if ovr:
            say(state, "LOOK", f"{s}: {len(ovr)} laws over a veto not dated on the last override vote, e.g. {ovr[:3]}")
        # A veto in the history of a record shown short of the governor (NY's S700B of 2017, 2026-12-09: vetoed, then
        # repassed by the Senate alone; the API's milestones went back to "Passed Senate" and it showed at passed one house).
        short = [r["nums"][0] for r in recs if r["stage"] in (0, 1, 2, 3) and "const" not in (r.get("topics") or [])
                 and any(VETO_LINE.search(t) and not re.search(r"line.item|item veto|items? vetoed", t, re.I)
                         for v in r["vers"] for _, t in v["actions"])]
        # A passage reconsidered and then failed, still counted (Maine's SD 771 of 2025-26, 2026-12-09: engrossed by the
        # Senate, reconsidered, "PASSAGE TO BE ENGROSSED FAILED"; shown as passed by both houses' flags at stage 2).
        undone = [r["nums"][0] for r in recs if r["stage"] <= 2 and r.get("passedS") and r.get("passedA") and not r.get("differ")
                  and not r.get("stalledPair") and any(RECONSIDER_FAIL.search(" | ".join(t for _, t in v["actions"])) for v in r["vers"])]
        if undone:
            say(state, "FAIL", f"{s}: {len(undone)} bills at one house or less with both houses' passage flags and a passage "
                               f"reconsidered and failed in their history, e.g. {undone[:4]}")
        if short:
            say(state, "FAIL" if len(short) > 3 else "LOOK",
                f"{s}: {len(short)} bills whose history has a veto, shown short of the governor's desk, e.g. {short[:4]}")


# Laws with a veto and no signature checked in both houses' journals (2026-12-15): each house voted it law
# "notwithstanding the veto of the Governor" (Oklahoma's House Journals, former.okhouse.gov/Journals/HJ<year>/, and Senate
# Journals, accessible.oksenate.gov; oklegislature.gov's bill pages are closed to robots). Not raised again.
OVERRIDES_CHECKED = {
    ("ok", 2015): {"SB549"},
    ("ok", 2019): {"HB2741", "HB2742", "HB2743", "HB2749", "HB2750", "HB3819", "HB4018", "HB4049", "SB1002", "SB1922"},
    ("ok", 2021): {"HB2046", "HB3501", "HB4412", "HB4457", "SB1695"},
}


def check_law_notes(state, loaded):
    import gzip, re as re_
    try:
        notes = json.load(open(os.path.join(HERE, "states", state, "law_notes.json")))
    except OSError:
        return
    norm = lambda n: re_.sub(r"(?<=\d)[A-Z]$", "", re_.sub(r"[\s.]", "", n).upper())  # (build_data.py's note_key())
    laws, bad, absent = {}, [], []
    for k, v in notes.items():
        s, _, num = k.partition(":")
        if not (s.isdigit() and num and isinstance(v, dict) and v.get("words") and str(v.get("source", "")).startswith("https://")):
            bad.append(f"{k} (needs words and an https source)")
            continue
        if v.get("recheck", "monthly") not in ("weekly", "monthly", "quarterly") or (v.get("next_date") and not re.match(r"\d{4}-\d\d-\d\d$", v["next_date"])):
            bad.append(f"{k} (recheck must be weekly, monthly or quarterly; next_date a day)")
        s = int(s)
        if s not in laws:
            if s in loaded:
                laws[s] = {norm(n) for r in loaded[s] if r["stage"] == 5 for n in r["nums"]}
            else:
                lp = os.path.join(HERE, "data", state, f"light_{s}.json.gz")
                laws[s] = {norm(n) for r in json.load(gzip.open(lp))["bills"] if r.get("stage") == 5 for n in r["nums"]} if os.path.exists(lp) else None
        if laws[s] is None:
            absent.append(k)
        elif norm(num) not in laws[s]:
            bad.append(f"{k} (no such law)")
    if bad:
        say(state, "FAIL", f"law_notes.json entries that show nowhere: {bad[:6]}")
    # (A session with no data here at all: a copy without that download, as a computer's; the site's has it.)
    if absent:
        say(state, "LOOK", f"law_notes.json entries for sessions with no data here: {absent[:6]}")


def check(state):
    P = importlib.import_module(f"states.{state}.profile")
    C = importlib.import_module(f"states.{state}.convert")
    print(f"== {P.STATE_NAME}")
    whole = {s: C.load_session(s) for s in importlib.import_module("states.window").shown(P.DATA, C.sessions())}
    loaded = {s: x[0] for s, x in whole.items()}
    if not loaded:  # (no session's data at all: the District's folder before its first LegiScan download crashed here)
        say(state, "FAIL", "no session's data to check (download missing?)")
        return
    # (Override results from their counts, as build_data.py sets them: states/vote_result.py's settle().)
    for recs in loaded.values():
        importlib.import_module("states.vote_result").settle(recs, state)
    check_overrides(state, loaded)
    check_named_committees(state, P, loaded)
    check_places(state, P, loaded)
    check_mass_failures(state, loaded)
    check_refiled(state, loaded)
    # Laws the Legislature referred to the voters (states/referred.py, 2026-12-03), marked as build_data.py marks them:
    # each entry must name a record that passed both houses; wording_check.js's P then LOOKs at those whose election is
    # over 60 days past with no result entered.
    REF = importlib.import_module("states.referred")
    for s, recs in loaded.items():
        gone = REF.missing(state, s, recs)
        if gone:
            say(state, "FAIL", f"{s}: ballot_results.json names referred laws that are no record: {gone[:4]}")
        short = [r["nums"][0] for r in recs if r["nums"][0] in REF.mark(state, s, recs) and r["stage"] < 3]
        if short:
            say(state, "FAIL", f"{s}: referred laws in ballot_results.json that never passed both houses: {short[:4]}")
    # (2026-12-15) What happened to a law later (states/<st>/law_notes.json, build_data.py's law_notes()): each entry must
    # name a law in a session on the site, full or light, or it never shows. FAIL.
    check_law_notes(state, loaded)
    # (2026-12-10) A result entered for a measure that's no record, or one that never passed both houses: Arizona's referred
    # statutes were left out, and a resolution's kind can change on the floor (SCR 1021 of 2024). LOOK: a new one may
    # wait for the next download.
    try:
        entered = json.load(open(os.path.join(HERE, "states", state, "ballot_results.json")))
    except (OSError, ValueError):
        entered = {}
    for s, recs in loaded.items():
        at = {REF.base(n): r["stage"] for r in recs for n in list(r.get("nums") or []) + list(r.get("base") or [])}
        odd = [k for k in entered if k.partition(":")[0] == str(s) and at.get(REF.base(k.partition(":")[2]), 0) < 3]
        if odd:
            say(state, "LOOK", f"{s}: ballot_results.json has results for measures not shown as passed by both houses: {odd[:6]}")
        desk = [r["nums"][0] for r in recs if r.get("ballot") and r["stage"] in (4, 5, 6)]
        if desk:
            say(state, "FAIL", f"{s}: measures for the voters shown at the governor's stages: {desk[:4]}")
    # (2027-01-02, after Congress, in every state: bills still on the governor's desk past the state's own deadline,
    # test/desk_check.py. Congress has its own, check_desk().)
    if state != "us":
        for level, msg in importlib.import_module("desk_check").check(state, {s: (x[0], x[2]) for s, x in list(whole.items())[-2:]}):
            say(state, level, msg)
    wording(state, loaded)
    check_caps(state, P, C, loaded)
    check_name_suffix(state, loaded)
    check_sitting_names(state, P, loaded)
    check_sponsor_spellings(state, P, loaded)
    check_stale_floor(state, P, loaded)
    check_specials(state, loaded)
    # A clerk's test entry kept as a bill (Rhode Island's H 9999 of 2023-25 in LegiScan's copy, "JUST A TEST"; 2026-12-02):
    # states/legiscan_convert.py's test_bill() leaves them out.
    for s, recs in loaded.items():
        tests = [r["nums"][0] for r in recs if TEST_TITLE.fullmatch(r.get("title") or "")]
        if tests:
            say(state, "FAIL", f"{s}: {len(tests)} test entries shown as bills, e.g. {tests[:4]}")
        # Titles ending in a period (California's subjects, "California AI Transparency Act.", 2026-12-09): a LOOK, since
        # build_data.py's compute() drops it for every state (New Jersey, Pennsylvania, Texas and Virginia write one on
        # nearly every title; some states write a title as a sentence: Alabama's "State holidays; to add Juneteenth as a state holiday."). An abbreviation's period isn't
        # one ("U.S.", "Inc."), nor a title written as Congress's
        # official titles are, "To amend the Public Health Service Act ...", for bills with no short title.
        dots = [r["title"] for r in recs if (r.get("title") or "").endswith(".") and not TITLE_ABBR.search(r["title"])
                and not TITLE_SENTENCE.match(r["title"])]
        if dots:
            say(state, "LOOK",
                f"{s}: {len(dots)} of {len(recs)} titles end in a period in the source, e.g. {dots[:3]}")
    check_twins(state, loaded)
    check_legistar_links(state, loaded)
    check_stalled_pairs(state, loaded)
    check_stalled_panels(state, loaded)
    check_governor_days(state, loaded)
    check_rereferrals(state, loaded)
    check_openstates(state, C, loaded)
    check_al_votes(state, loaded)
    check_law_list(state, C, loaded)
    # (2026-12-18) A state's own official count of laws and vetoes, where its converter has one (`official_counts()`:
    # Oklahoma's Secretary of State's file of enrolled measures, states/ok/sos.py).
    if hasattr(C, "official_counts"):
        for s, recs in loaded.items():
            for kind, msg in C.official_counts(s, recs):
                say(state, kind, msg)
    # A veto overridden later, still shown as a veto (states/overrides.py, docs/data-traps.md, 2026-12-03): Massachusetts
    # 2021-22's light H4005-H4018 (chapters of the session laws), Idaho 2023's H 292 ("Veto OVERRIDDEN by both House and
    # Senate", chapter 200), Kansas's SB 117 and Hawaii's SB 2077 of 2015-16. A vetoed record whose history, after its
    # last whole-bill veto, names a chapter or act, a signing, or an override in two houses (one in Nebraska and the
    # District) became law.
    OV = importlib.import_module("states.overrides")
    uni = state in ("ne", "dc") or bool(getattr(P, "UNICAMERAL", False))
    for s, recs in loaded.items():
        later = [(r["nums"][0], hit) for r in recs if r["stage"] == 6
                 for hit in [OV.after_veto([a for v in r["vers"] for a in v["actions"]], uni)] if hit]
        if later:
            say(state, "FAIL", f"{s}: {len(later)} bills shown vetoed whose history says they became law after the veto, "
                               f"e.g. {later[:3]}")
        # The same from the votes (H.R. 185's lesson, 2026-12-21: its override went live on the chambers' own roll calls
        # hours before Congress.gov's history said so): a bill not shown as law whose last override vote after the veto
        # carried in every house. A vote marked passed ("P") is a FAIL; one judged by two-thirds of those voting only a LOOK
        # (some constitutions count members elected, some need only a majority).
        houses = {h for r in recs for v in r["votes"] if v[1] == "F" for h in [v[0]] if h}
        need = 1 if uni or len(houses) == 1 else 2
        sure, maybe = [], []
        for r in recs:
            vday = ((r.get("keyDates") or [""] * 7) + [""] * 7)[6] or ""
            if r["stage"] == 5 or not vday:
                continue
            last = {}
            for v in sorted((v for v in r["votes"] if v[1] == "F" and v[3] and str(v[3])[:10] >= vday[:10]
                             and re.search(r"overrid|notwithstanding|veto", v[2] or "", re.I)), key=lambda v: str(v[3])):
                last[v[0]] = v
            if len(last) < need:
                continue
            marks = [v[7] if len(v) > 7 else None for v in last.values()]
            if all(m == "P" for m in marks):
                sure.append(r["nums"][0])
            elif all(m == "P" or (m is None and v[4] * 3 >= 2 * (v[4] + v[5]) and v[4]) for m, v in zip(marks, last.values())):
                maybe.append(r["nums"][0])
        if sure:
            say(state, "FAIL", f"{s}: {len(sure)} bills not shown as law whose override votes passed in every house, e.g. {sure[:4]}")
        if maybe:
            say(state, "LOOK", f"{s}: {len(maybe)} bills not shown as law whose override votes got two-thirds of those voting "
                               f"in every house (law?), e.g. {maybe[:4]}")
    # The law sections bills change (states/<st>/law_refs.py, New York's "Laws it changes", 2026-12-03): how many law
    # codes read whole, how many sections have a heading, and an added section that reuses an existing number
    # (docs/data-traps.md). The newest session: the headings are the laws as they read now.
    if os.path.exists(os.path.join(HERE, "states", state, "law_refs.py")):
        s = max(loaded)
        for level, msg in importlib.import_module(f"states.{state}.law_refs").checks(loaded[s]):
            say(state, level, f"{s}: {msg}")
    check_fiscal(state, loaded)
    check_journals(state, loaded)
    check_history_dates(state, C, loaded)
    check_committee_order(state, loaded)
    check_version_diffs(state, loaded)
    # A download that reads only what changed (the District's LIMS, states/dc/fetch_lims.py, 2026-12-03: a record's details
    # are read again only when its list entry changes) can fall behind with no error: a converter's freshness() names what's
    # behind (docs/data-traps.md).
    if hasattr(C, "freshness"):
        for level, msg in C.freshness():
            say(state, level, msg)
    # A converter's own checks of its sources (Arizona: apps.azleg.gov's codes, and its stages beside Open States').
    for level, msg in (getattr(C, "source_checks", None) or (lambda _: []))(loaded):
        say(state, level, msg)
    # Committee reports' signatures (AK, WA, ME: votes of kind "R") aren't votes: the vote checks below never see them.
    # Each signer is a seat ("H:12|Carrick"), a member with no seat now ("S|Hughes"), or no member of the committee's
    # house ("H?Name"), which is the name read wrongly (or a list split wrongly).
    for s, recs in loaded.items():
        for r in recs:
            r["reports"] = [v for v in r["votes"] if v[1] == "R"]
            r["votes"] = [v for v in r["votes"] if v[1] != "R"]
        reps = [(r["nums"][0], v) for r in recs for v in r["reports"]]
        if reps:
            loose = [(n, m) for n, v in reps for m, _ in v[6] if "?" in m]
            bad = sorted({n for n, v in reps if not v[2] or not v[3] or not v[6]})
            say(state, "FAIL" if len(loose) > 0.01 * sum(len(v[6]) for _, v in reps) else "LOOK",
                f"{s}: {len(reps)} committee reports with {sum(len(v[6]) for _, v in reps)} signatures; {len(loose)} signers "
                f"not matched to a member of the house{f', e.g. {collections.Counter(m for _, m in loose).most_common(4)}' if loose else ''}")
            if bad:
                say(state, "FAIL", f"{s}: {len(bad)} committee reports with no committee, day or signers, e.g. {bad[:4]}")
            # (Signers counted, not named: Delaware's "H#8 members" favorable. The groups add up to the report's count.)
            counts = sorted({n for n, v in reps if any(re.match(r"[A-Z]#\d", m) for m, _ in v[6])
                             and sum(int(re.match(r"[A-Z]#(\d+)", m).group(1)) for m, _ in v[6]) != v[4] + v[5]})
            if counts:
                say(state, "FAIL", f"{s}: {len(counts)} committee reports whose counted signers don't add up, e.g. {counts[:4]}")
            # A signer named twice on one report (a list read twice, two members matched to one seat), and reports dated a
            # day the bill's history has no line on (ME's bill pages show only the latest report's division: LD 1343 of
            # 2025-26 was divided in May 2025 and again in February 2026, so a page's signers belong to its latest report).
            twice = sorted({n for n, v in reps if len({m for m, _ in v[6]}) < len(v[6])})
            if twice:
                say(state, "FAIL" if len(twice) > 0.005 * len(reps) else "LOOK",
                    f"{s}: {len(twice)} committee reports naming a signer twice, e.g. {twice[:4]}")
            days = {r["nums"][0]: {a[0] for x in r["vers"] for a in x["actions"]} for r in recs if r["reports"]}
            off = sorted({n for n, v in reps if str(v[3])[:10] not in days.get(n, set())})
            if off:
                say(state, "LOOK", f"{s}: {len(off)} committee reports on a day with no history line, e.g. {off[:4]}")

    # The shared topics, with the shared names.
    mine = {k: v[0] for k, v in P.TOPICS.items()}
    # (Congress adds topics no state needs, and names "gov" for itself: P.EXTRA_TOPICS, P.TOPIC_NAMES.)
    shared = {**TOPICS, **getattr(P, "TOPIC_NAMES", {})}
    off = {k: mine.get(k) for k in shared if mine.get(k) != shared[k]} | {k: v for k, v in mine.items() if k not in shared and k not in getattr(P, "EXTRA_TOPICS", ())}
    if off:
        say(state, "FAIL", f"topics differ from the shared list: {off}")

    for s, recs in loaded.items():
        # (Constitutional amendments stop at "passed both houses": they go to the voters, not the governor.)
        stages = collections.Counter(r["stage"] for r in recs if not (r["stage"] == 3 and ("const" in r["topics"] or r.get("ballot"))))
        # Count bills by stage against the Legislature's own totals (signed, vetoed).
        say(state, "LOOK", f"{s}: {len(recs)} bills; signed {stages[5]}, vetoed {stages[6]}, passed both houses but not "
                           f"sent {stages[3]}, on the governor's desk {stages[4]} (compare with the official totals)"
                           + chapters_line(recs))
        # Bills whose contents became law inside a larger bill (states/part_of.py, 2026-11-26): the record's own lines
        # ("Incorporated into SB 2508") or the profile's PART_OF. Listed to read over: each should name a law that carries it.
        from states import part_of as PO
        own = getattr(P, "part_of_number", None)
        found = PO.targets(recs, PO.fixed_for(P, s), own and (lambda t, s=s: own(t, s)), PO.statements(P.DATA, s))
        inside, into = PO.find(recs, found=found), PO.into(recs, found=found)
        # (Each source's share: a record's own line, a law's list, a summary, the profile's PART_OF, a summary of the law
        # naming the bills it took in (Minnesota's House Research and Senate summaries: "[H.F. 2017]", 2026-11-30).)
        if found:
            say(state, "LOOK", f"{s}: bills that went into another, by source: {dict(collections.Counter(v[2] for v in found.values()))}")
        # (The laws that took in five or more: where a committee's omnibus bill gathers bills, build_data.py's
        # omnibus_comms() and the panel's ask to include a bill in it, 2026-11-30.)
        big = collections.Counter(v[0] for v in inside.values())
        big = [f"{n} {k}" for n, k in big.most_common(5) if k >= 5]
        if big:
            say(state, "LOOK", f"{s}: laws that took in 5 or more bills: {', '.join(big)}")
        # Budget and omnibus bills (states/omnibus.py, 2026-11-30): how many, and a few to read over.
        from states import omnibus as OM
        om = sorted(OM.find(recs, state))
        if om:
            say(state, "LOOK", f"{s}: {len(om)} budget or omnibus bills ({sum(recs[i]['stage'] == 5 for i in om)} laws), e.g. "
                               f"{[recs[i]['nums'][0] + ' ' + recs[i]['title'][:50] for i in om[:3]]}")
        # (And bills whose history says they went into a bill that isn't a law: "Now part of HB148", 2026-11-29.)
        if into:
            say(state, "LOOK", f"{s}: {len(into)} bills now part of another bill that isn't a law, e.g. "
                               f"{[recs[i]['nums'][0] + ' -> ' + v[0] + ' ' + v[1] for i, v in list(into.items())[:4]]}")
            # (Each names a bill of the session and a day of the bill's own history.)
            nums = {n for r in recs for n in r["nums"]}
            bad = [recs[i]["nums"][0] for i, v in into.items() if v[0] not in nums or (v[1] and v[1] not in
                   {a[0].replace("-", "") for x in recs[i]["vers"] for a in x["actions"]})]
            if bad:
                say(state, "FAIL", f"{s}: {len(bad)} bills now part of a bill not in the session or on a day with no history line, e.g. {bad[:4]}")
        if inside:
            laws = collections.Counter(v[0] for v in inside.values())
            say(state, "LOOK", f"{s}: {len(inside)} bills passed as part of another bill that became law, into {len(laws)} laws "
                               f"(most: {', '.join(f'{n} {c}' for n, c in laws.most_common(3))}), e.g. "
                               f"{[recs[i]['nums'][0] + ' -> ' + v[0] for i, v in list(inside.items())[:4]]}")
        # Sponsors named only in another document: Idaho's committee bills name the member who asked for them in the
        # Statement of Purpose's "Contact:" section, matched to the year's members. A session where most don't match (a
        # new layout, a member list that didn't load) shows committees again; names titled as legislators that match no
        # member mean the matching slipped.
        if hasattr(C, "contact_stats"):
            cs = C.contact_stats(s)
            if cs["statements"]:
                say(state, "LOOK", f"{s}: {cs['own']} of {cs['statements']} statements name a member of the bill's house as "
                                   f"its contact, {cs['other']} only one of the other house; none named: {cs['none'][:5]}")
                if cs["statements"] >= 50 and cs["own"] < 0.6 * cs["statements"]:
                    say(state, "FAIL", f"{s}: only {cs['own']} of {cs['statements']} statements' contacts matched a member "
                                       f"of the bill's house")
                if cs["missed"]:
                    say(state, "FAIL" if len(cs["missed"]) > max(3, 0.01 * cs["statements"]) else "LOOK",
                        f"{s}: {len(cs['missed'])} contacts titled as legislators match no member, e.g. {cs['missed'][:5]}")
        # A bill that passed both houses passed each one (missing votes, one-house conference reports).
        missing = [r["nums"][0] for r in recs if r["stage"] >= 3 and not (r["passedS"] and r["passedA"])]
        if missing:
            say(state, "FAIL", f"{s}: {len(missing)} bills past both houses without both houses' passage, e.g. {missing[:4]}")
        # (Sent to the governor with one house's passage missing from the record: kept at the passages' stage, a LOOK to
        # check by hand. New York's A8392 of 2025, delivered 2026-12-08 with no Senate passage in either house's record.)
        sent_early = [r["nums"][0] for r in recs if r["stage"] < 3 and len(r.get("keyDates") or []) > 4 and r["keyDates"][4]
                      and "const" not in (r.get("topics") or [])]
        if sent_early:
            say(state, "LOOK", f"{s}: {len(sent_early)} bills sent to the governor whose record lacks a house's passage "
                               f"(shown at the passages' stage; check the legislature's pages), e.g. {sent_early[:4]}")
        # Passed both houses while the houses still disagree: MA's "House NON-concurred in the Senate amendment", read as
        # a concurrence, then "Committee of conference appointed" (H5576 of 2025-26, and 12 more). A bill whose last step
        # is a refusal to concur or a conference committee's appointment hasn't passed both houses in one version.
        split = [r["nums"][0] for r in recs if r["stage"] == 3 and "const" not in r["topics"] and r["vers"][0]["actions"]
                 and re.search(r"\bnon-?concur|refuse[sd]? to concur|conference (?:committee )?(?:appointed|requested)|"
                               r"committee of conference appointed|appointed? (?:a )?conference committee",
                               r["vers"][0]["actions"][-1][1], re.I)]
        if split:
            say(state, "FAIL" if len(split) > 0.002 * len(recs) else "LOOK",
                f"{s}: {len(split)} bills shown as passed both houses whose last step is a refusal to concur or a conference "
                f"committee, e.g. {split[:4]}")
        # A passage that never took effect: a bill shown as passed by one house that then died in that same house (MS's
        # HB 1602 of 2026: passed, held there by a motion to reconsider entered and never decided, "Died On Calendar").
        lower = getattr(P, "LOWER_NAME", "Assembly")
        undone = [r["nums"][0] for r in recs if r["stage"] == 2 and r["passedS"] != r["passedA"] and r["vers"][0]["actions"]
                  and re.search(rf"\bdied (?:in|on) (?:the )?{'Senate' if r['passedS'] else lower} (?:committee|calendar)", r["vers"][0]["actions"][-1][1], re.I)]
        # (Not "Died in House at Sine Die adjournment", AR's line for a bill back in its own house when the session ends.)
        if undone:
            say(state, "FAIL" if len(undone) > 0.005 * len(recs) else "LOOK",
                f"{s}: {len(undone)} bills passed by one house that then died in that house (a passage undone?), e.g. {undone[:4]}")
        # A passage a later vote in that house undid: AR's HB 1934 of 2025, "Read the third time and passed.", then "Upon
        # Sounding of the Ballot HB1934 failed." and "Returned to the House as Failed to Pass" (2026-11-30): shown as passed
        # by the Senate too. A bill shown as passed by both houses (not yet sent) whose history, after its last passage line,
        # says it failed to pass (not one marked as passed in different versions: ND's conference bills whose repassage
        # failed, HB 1086 of 2023, are that). Maine's "FAILED PASSAGE TO BE ENACTED" after both engrossed (LD 299 of 2025) is a LOOK.
        failed_after = []
        for r in recs:
            acts = r["vers"][0]["actions"] if r["vers"] else []
            if r["stage"] != 2 or not (r["passedS"] and r["passedA"]) or r.get("differ") or not acts:
                continue
            last_pass = max((i for i, a in enumerate(acts) if re.search(r"\bpass(?:ed|age)\b", a[1], re.I)
                             and not re.search(r"\bfail", a[1], re.I)), default=-1)
            if any(re.search(r"\bfailed (?:to pass|of passage)\b|\bupon (?:sounding|verification) of the (?:ballot|roll)\b.*\bfailed\b|^FAILED\.?$",
                             a[1], re.I) for a in acts[last_pass + 1:]):
                failed_after.append(r["nums"][0])
        if failed_after:
            say(state, "FAIL" if len(failed_after) > 0.002 * len(recs) else "LOOK",
                f"{s}: {len(failed_after)} bills shown as passed by both houses whose history then says a vote failed to pass "
                f"(a passage undone?), e.g. {failed_after[:4]}")
        # Both houses' passage flags at stage 2 with nothing saying they differ (no "differ", rewrite or engrossed pair):
        # passed both houses, waiting for a later line (Mississippi's "Returned For Enrolling", 2026-12-11: JR 201 of the
        # third special session, adopted by both houses, read "Passed the Senate" for a day; docs/data-traps.md).
        both_unmarked = [r["nums"][0] for r in recs if r["stage"] == 2 and r.get("passedS") and r.get("passedA")
                         and not r.get("differ") and not r.get("rewrite") and not r.get("stalledPair")
                         and not any(re.search(r"\bfail|reconsider|engross", t or "", re.I) for v in r["vers"] for _, t in v["actions"][-3:])]
        if both_unmarked:
            say(state, "LOOK", f"{s}: {len(both_unmarked)} bills at one house with both houses' passage and nothing saying the "
                               f"versions differ (passed both, read late?), e.g. {both_unmarked[:4]}")
        # Passed both houses in different versions (2026-11-29, Congress's HR 2347 of 2025: the House passed it, the Senate
        # passed it with its own text, and it showed as passed by the Senate alone, with senators asked for a floor vote they'd
        # taken). A converter that can tell sets "differ" (the house whose changes the other must agree to) on a stage-2
        # record; one that passed both houses with no "differ" and no reset (keyDates[3]) may be that case unmarked.
        differ = [r for r in recs if r.get("differ")]
        bad = [r["nums"][0] for r in differ if r["stage"] != 2 or not (r["passedS"] and r["passedA"])]
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} bills marked as passed in different versions that aren't at stage 2 with both "
                               f"houses' passage, e.g. {bad[:4]}")
        # Bills whose text the second house replaced (2026-11-29, Congress's "vehicle" bills, HR 2347 of the 119th: a tax bill
        # the Senate passed as its permitting-reform package; 2026-12-09, a state's "gut and amend", states/rewrites.py: NC's
        # H565 of 2025, organ donation when the House passed it, AI in insurance since the Senate Health Care Committee's
        # substitute). "rewrite" is [the house, the day, the earlier version] (a state's adds the committee and the earlier
        # version's official name). Congress's only on a bill both houses passed (stage 2 marked "differ", or later); a state's
        # from stage 2, on a bill the first house passed. Never below stage 2: nothing was voted on before.
        rw = [r for r in recs if r.get("rewrite")]
        first_passed = lambda r: r["passedA"] if r["rewrite"][0] == "S" else r["passedS"]
        bad = [r["nums"][0] for r in rw if r["stage"] < 2 or not first_passed(r) or len(r["rewrite"]) not in (3, 5, 6) or not r["rewrite"][1]
               or (len(r["rewrite"]) == 3 and not ((r["stage"] == 2 and r.get("differ")) or r["stage"] >= 3))]
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} bills marked as rewritten by the second house that the first house hadn't "
                               f"passed (or below stage 2, or not in [house, day, words, committee, name(, short title)]), e.g. {bad[:4]}")
        # A law made from a rewritten bill has a floor vote on the new text: a passage or roll call on or after the rewrite
        # (the second house's passage, the first house's agreeing to it). Without one, the rewrite's day or the stage is wrong.
        def voted_after(r):
            day = r["rewrite"][1]
            kd = list(r.get("keyDates") or [])
            passes = [d for j in (1, 2) for d in ((kd[j] if j < len(kd) else "") or "").split(";") if d]
            return any(d >= day for d in passes) or any(v[1] == "F" and str(v[3] or "")[:10] >= day for v in r.get("votes") or [])
        unvoted = [r["nums"][0] for r in rw if r["stage"] == 5 and not voted_after(r)]
        if unvoted:
            say(state, "FAIL", f"{s}: {len(unvoted)} laws marked as rewritten with no floor vote on the new text (no passage or "
                               f"roll call on or after the rewrite), e.g. {unvoted[:4]}")
        if rw:
            say(state, "LOOK", f"{s}: {len(rw)} bills whose text the second house replaced ("
                               + ", ".join(f"{r['nums'][0]} by the {'Senate' if r['rewrite'][0] == 'S' else 'House'} {r['rewrite'][1]}"
                                           for r in rw[:8]) + ("..." if len(rw) > 8 else "") + "); "
                               + f"{sum(1 for r in rw if not r['rewrite'][2])} with no words for the earlier version; "
                               + f"{sum(1 for r in rw if r['stage'] == 2 and not r.get('differ'))} still before the second house's floor vote")
        # A change of subject since the first house's vote that isn't marked as a rewrite (North Carolina, California,
        # Illinois: the converter's "subjectWas", [the day the first house passed it, its name then], when that name shares
        # nothing with the name now): a rename (NC's "NIL" bill, "College Sports Updates"), the same subject widened, a
        # budget spot bill ("budget": California's, counted, not marked), or a rewrite the converter's rule misses.
        missed = [r for r in recs if r.get("subjectWas") and not r.get("rewrite")]
        spots = [r for r in missed if "budget" in r["subjectWas"][2:]]
        missed = [r for r in missed if r not in spots]
        if missed or spots:
            say(state, "LOOK", f"{s}: {len(missed)} bills whose name at the first house's vote shares nothing with their name now, "
                               f"not marked as rewritten: "
                               + "; ".join(f"{r['nums'][0]} “{r['subjectWas'][1][:50]}” -> “{r['title'][:50]}”" for r in missed[:6])
                               + ("..." if len(missed) > 6 else "")
                               + (f"; and {len(spots)} budget spot bills filled in as budget bills (not marked)" if spots else ""))
        # How different the two houses' versions are (2026-12-05, the owner): Congress compares the two texts
        # (states/us/differ.py, read by fetch.py), so every bill passed in different versions has a level; a state has
        # one from its texts or the amendment's label where it can (states/differ_level.py, applied by build_data.py).
        from states import differ_level as DL
        for r in differ:
            DL.of_record(r, state, s)
        levels = collections.Counter((r.get("differHow") or {}).get("lv") or "unknown" for r in differ)
        if differ:
            say(state, "LOOK", f"{s}: how different the versions are: " + ", ".join(f"{k} {n}" for k, n in sorted(levels.items()))
                + "; e.g. " + "; ".join(f"{r['nums'][0]} {(r.get('differHow') or {}).get('lv', '?')}"
                                        + (f" (adds {', '.join(r['differHow']['add'][:2])})" if (r.get('differHow') or {}).get('add') else "")
                                        for r in differ[:4]))
        if state == "us":
            # (An override line whose own count says the opposite of its words: 2026-12-18, H.R. 185's House override,
            # 415-5, written "The House failed to override the veto", and the bill shown as "Veto stands" though law.)
            wrong = []
            for r in recs:
                for v in r.get("vers") or []:
                    for a in v.get("actions") or []:
                        txt = str(a[1] if len(a) > 1 else "")
                        m = re.match(r"The (?:House|Senate) (voted|failed) to override the veto", txt)
                        tl = m and re.search(r"\(2/3 required\):\s*(\d+)\s*-\s*(\d+)|Yea-Nay Vote\.\s*(\d+)\s*-\s*(\d+)", txt)
                        if tl:
                            y, nn = int(tl.group(1) or tl.group(3)), int(tl.group(2) or tl.group(4))
                            if (m.group(1) == "voted") != (3 * y >= 2 * (y + nn)):
                                wrong.append(f"{v.get('p') or r['nums'][0]} {y}-{nn} '{m.group(1)}'")
            if wrong:
                say(state, "FAIL", f"{s}: {len(wrong)} override lines whose own count says the opposite, e.g. {wrong[:4]}")
            # (A passage of the last 30 days is a LOOK: GovInfo posts the engrossed amendment days to weeks after the vote,
            # and fetch.py reads it once BILLSTATUS lists it. HR 4931 of the 119th, passed by the Senate with an amendment on
            # 2026-12-07, had no "Engrossed Amendment Senate" text on 2026-12-08.)
            passed_on = lambda r: max((x.replace("-", "")[:8] for i in (1, 2) for x in str(r["keyDates"][i] or "").split(";") if x), default="")
            recent = (date.today() - timedelta(days=30)).strftime("%Y%m%d")
            bad = [r["nums"][0] for r in differ if (r.get("differHow") or {}).get("lv") not in ("small", "substantial", "rewrote")]
            new = [n for n in bad if passed_on(next(r for r in differ if r["nums"][0] == n)) >= recent]
            bad = [n for n in bad if n not in new]
            if new:
                say(state, "LOOK", f"{s}: {len(new)} bills passed in different versions in the last 30 days with no level yet "
                                   f"(GovInfo hasn't posted the amendment's text), e.g. {new[:4]}")
            if bad:
                say(state, "FAIL", f"{s}: {len(bad)} bills passed in different versions with no level (their texts not read? "
                                   f"fetch.py's differ_texts()), e.g. {bad[:4]}")
        unmarked = [r["nums"][0] for r in recs if r["stage"] == 2 and "const" not in r["topics"] and not r.get("differ")
                    and r["passedS"] and r["passedA"] and not (len(r["keyDates"]) > 3 and r["keyDates"][3])]
        if differ or unmarked:
            conf = sum(1 for r in differ if r.get("conf"))
            eg = [r["nums"][0] for r in differ[:4]]
            say(state, "LOOK", f"{s}: {len(differ)} bills passed both houses in different versions"
                               + (f" ({conf} in conference), e.g. {eg}" if differ else "")
                               + f"; {len(unmarked)} at stage 2 with both houses' passage and no mark"
                               + (f", e.g. {unmarked[:4]}" if unmarked else ""))
        # A record whose kind disagrees with its title: SC's bill search lists S 729 of 2025-26 ("A CONCURRENT RESOLUTION TO
        # REQUEST ...") as a General Bill. Resolutions are left out (other than constitutional amendments): decide by the title.
        resol = [r["nums"][0] for r in recs if "const" not in r["topics"] and
                 re.match(r"^\W*(?:an? )?(?:senate |house |assembly )?(?:concurrent )?resolution\b", r["summary"] or "", re.I)]
        if resol:
            say(state, "FAIL" if len(resol) > 0.005 * len(recs) else "LOOK", f"{s}: {len(resol)} records whose title says they're resolutions, e.g. {resol[:4]}")
        # The 4th key date is a passage undone between a two-year session's years (New York's January return to committee,
        # Washington's end-of-first-session return): only states whose page explains it (STATE.resetNote) fill it in.
        if any(r["keyDates"][3] for r in recs) and "resetNote(" not in open(os.path.join(HERE, "states", state, "profile.js")).read():
            say(state, "FAIL", f"{s}: the 4th key date (a passage undone between years) is filled in, with no resetNote to explain it")
        # Committee names carrying a motion's tail: a failed motion to refer read as a referral (IN's "Referred to
        # Committee on Ways and Means pursuant to House Rule 84; Failed, Roll Call 185: yeas 28, nays 59").
        tails = sorted({c for r in recs for c in r["comms"] if re.search(r"\b(?:failed|roll call|yeas|nays|pursuant to)\b|;", c, re.I)})
        if tails:
            say(state, "FAIL", f"{s}: {len(tails)} committee names carry a motion's wording, e.g. {tails[:3]}")
        # A summary line that is the title again with a stock tail: Iowa's was the official title, whose only difference
        # from the title is ", and including effective date provisions" (2026-11-22).
        norm_t = lambda t: re.sub(r"[^a-z0-9 ]", "", (t or "").lower()).split()
        # (Only a stock tail: many states' summary line is the full title, which starts with the short one.)
        stock = re.compile(r"^(?:and )?(?:including|providing|making|with) (?:an )?(?:effective dates?|applicability|retroactive|"
                           r"penalties|transition)[a-z ]*(?:provisions?|applicable)?$")
        echo = [r["nums"][0] for r in recs if r["summary"] and (st := norm_t(r["title"])) and len(st) >= 3
                and (sm := norm_t(r["summary"]))[:len(st)] == st and len(sm) > len(st) and stock.match(" ".join(sm[len(st):]))]
        if echo:
            say(state, "FAIL" if len(echo) > 0.05 * len(recs) else "LOOK",
                f"{s}: {len(echo)} summary lines are the title with a stock tail, e.g. {echo[:4]}")
        # (The same words as the title: the rows leave it out, an opened bill shows it. NE, WV and others: only a LOOK.)
        same = [r["nums"][0] for r in recs if r["summary"] and norm_t(r["summary"]) == norm_t(r["title"])]
        if same:
            say(state, "LOOK", f"{s}: {len(same)} summary lines repeat the title word for word, e.g. {same[:4]}")
        # A doubled word in history lines: Congress.gov's "Referred to the The Subcommittee on ..." (states/us/convert.py
        # drops it; billfacts.js's plainAction() made its own "the The Committee On ..." of written-out referrals, fixed
        # 2026-11-22).
        doubled = [r["nums"][0] for r in recs for v in r["vers"] for _, t in v["actions"] if re.search(r"\bthe the\b", t, re.I)]
        if doubled:
            say(state, "FAIL" if len(doubled) > 0.001 * len(recs) else "LOOK",
                f"{s}: {len(doubled)} history lines with \"the the\", e.g. {doubled[:4]}")
        # Committee pass rates that look wrong (sponsors' amendments read as committee votes).
        fate = collections.Counter(r["commFate"] for r in recs)
        say(state, "LOOK", f"{s}: first committee: {fate['passed']} approved, {fate['held']} held, {fate['defeated']} voted down, "
                           f"{fate['none']} no action ({100 * fate['passed'] // max(1, len(recs))}% approved)")
        # Floor-vote wording not read as a passage.
        odd = collections.Counter()
        for r in recs:
            for _, t in r["vers"][0]["actions"]:
                if re.search(r"\bpassed\b|rescind|reconsider", t, re.I) and not t.startswith("PASSED") and \
                        not re.search(r"passed (to (engrossment|third|3rd|second|2nd)|by indefinitely|over)|Passed by|"
                                      r"to engrossment|Bill text as passed|Reported|Committee|Passed Both Houses|Motion (Filed )?to Reconsider", t, re.I):
                    odd[re.sub(r"\(.*", "", re.sub(r"\d+", "#", t))[:70]] += 1
        if odd:
            say(state, "LOOK", f"{s}: history lines mentioning passage not read as one: " +
                "; ".join(f"{n}× {k}" for k, n in odd.most_common(4)))
        # A line read by its opening words when it ends in another step: WA's "Rules Committee relieved of further
        # consideration.  On motion, referred to Ways & Means." was read as placed on the floor (SB 5659 of 2025-26).
        # A bill shown on the floor whose last line sends it to a committee (not Rules, Assignments or a calendar).
        refloor = []
        for r in recs:
            acts = sorted(r["vers"][0]["actions"], key=lambda a: a[0] or "") if r["stage"] == 1 else []
            if acts and re.search(r"\b(?:re-?)?referred to (?!(?:the )?(?:\w+ )?(?:Rules|Assignments|Calendar|third|3rd|second|2nd|"
                                  r"engross|enroll|floor|Senate\b|House\b|Assembly\b|Governor))", acts[-1][1], re.I):
                refloor.append(r["nums"][0])
        if refloor:
            say(state, "FAIL" if len(refloor) > 0.005 * len(recs) else "LOOK",
                f"{s}: {len(refloor)} bills shown on the floor whose last line refers them to a committee, e.g. {refloor[:4]}")
        # Histories out of order: some lines with a time and some with only a date (MA's S2913: sorting by the full
        # time put "Read second" after "Laid before the Governor"). Sort by day and keep the file's order within a day.
        unsorted = [r["nums"][0] for r in recs for v in r["vers"] if any(a[0] > b[0] for a, b in zip(v["actions"], v["actions"][1:]) if a[0] and b[0])]
        # (A few are the source's own order: New York's Senate lines after a substitution.)
        if unsorted:
            say(state, "FAIL" if len(unsorted) > 0.01 * len(recs) else "LOOK",
                f"{s}: {len(unsorted)} bills with history lines out of date order, e.g. {unsorted[:4]}")
        # A last action's day with no history line on it: the status rows (/your-bills/, /list/, the front page) then show a
        # date and no wording (IA and HI dated a bill by paperwork the history leaves out, "Subcommittee: ...": HF 29 of 2025).
        blank = [r["nums"][0] for r in recs if r["last"] and any(v["actions"] for v in r["vers"])
                 and not any(a[0] == r["last"] for v in r["vers"] for a in v["actions"])]
        if blank:
            say(state, "FAIL" if len(blank) > 0.01 * len(recs) else "LOOK",
                f"{s}: {len(blank)} bills whose last action's day has no history line, e.g. {blank[:4]}")
        # The governor's action twice, days apart: DE's bill histories copy a substitute's lines under the day they were
        # copied (HS 2 for HB 168 of 2023-24: signed 9/30/24, copied 10/2/24); read the substitute's own history.
        GOV_ACT = re.compile(r"^(?:(?:Signed|Approved|Vetoed) by (?:the )?[Gg]overnor\b|VETOED$)")
        twice = [r["nums"][0] for r in recs for v in r["vers"][:1]
                 if any(len({d for d, t in v["actions"] if t == x}) > 1 for x in {t for _, t in v["actions"] if GOV_ACT.match(t)})]
        if twice:
            say(state, "FAIL" if len(twice) > 0.01 * len(recs) else "LOOK",
                f"{s}: {len(twice)} bills with the governor's action on two different days, e.g. {twice[:4]}")
        # Law numbers on bills that aren't laws: ND's Session Laws give vetoed measures chapter numbers too (HB 1273 of 2023,
        # "Measure Vetoed", chapter 586); a chapter number alone doesn't make a law.
        # (A law referred to the voters keeps its chapter: enacted, then sent to them. states/referred.py.)
        numbered = [r["nums"][0] for r in recs if r.get("chapter") and r["stage"] != 5 and not (r.get("ballot") and r["stage"] == 3)]
        if numbered:
            say(state, "FAIL", f"{s}: {len(numbered)} bills that aren't laws carry a law number, e.g. {numbered[:4]}")
        # A veto read as overridden: KY's SB 70 of 2026 was vetoed after the session and "delivered to Secretary of State"
        # with no chapter, a line laws over a veto also carry. A law with a veto date should show the override.
        ovr = re.compile(r"overrid|over (?:the )?(?:governor'?s? )?veto|notwithstanding|not sustained", re.I)
        # (Not a law signed the day of its veto: a line-item veto, WY's HB 195 and SF 96 of 2023, "VETOED" then "SIGNED".)
        unover = [r["nums"][0] for r in recs if r["stage"] == 5 and r["keyDates"][6] and r["keyDates"][6] != r["keyDates"][5]
                  and not any(ovr.search(t) for v in r["vers"] for _, t in v["actions"])]
        if unover:
            say(state, "LOOK", f"{s}: {len(unover)} laws vetoed with no override in their history (a veto read as overridden?), e.g. {unover[:4]}")
        # The governor's action with no date of its own: MD's bill list has none, and its laws and vetoes were shown on the
        # bill's last legislative day (SB 448 of 2026: April 9; vetoed May 22); the dates are on each bill's page.
        # Laws and vetoes should each carry the day of the governor's action (or of the override).
        undated = [r["nums"][0] for r in recs if (r["stage"] == 5 and not r["keyDates"][5]) or (r["stage"] == 6 and not r["keyDates"][6])]
        if undated:
            say(state, "LOOK", f"{s}: {len(undated)} of {sum(r['stage'] in (5, 6) for r in recs)} laws and vetoes with no date "
                               f"for the governor's action, e.g. {undated[:4]}")
        # A veto message that never arrived: New York's memos come from the Senate API's vetoMessages, often days after
        # the veto (S1239 of 2025, vetoed 2026-11-20 as "VETOED MEMO.19", had none that day), and a run that kept the
        # last copy (fetch_bills.py --if-changed) would keep showing none. In a state whose vetoes carry messages, the
        # vetoes of the last year more than 14 days old without one. (A state's own gaps, vetoes the files give no
        # message for, show here too; this is to read over, not a failure. Pocket vetoes are left out: New York's say
        # "no veto message issued", as A8883 of 2025's.)
        if any(r.get("vetoMemo") for rs in loaded.values() for r in rs):
            today = date.today()
            late = [r["nums"][0] for r in recs if r["stage"] == 6 and r["keyDates"][6]
                    and today - timedelta(days=365) <= date.fromisoformat(r["keyDates"][6][:10]) <= today - timedelta(days=14)
                    and not (r.get("vetoMemo") or {}).get("text")
                    and not any(re.search(r"pocket veto", t, re.I) for v in r["vers"] for _, t in v["actions"])]
            if late:
                say(state, "LOOK", f"{s}: {len(late)} bills vetoed 2 weeks to a year ago with no veto message, e.g. {late[:4]}")
        # A veto message filed under the wrong bill (2026-11-22, when messages came from shared documents: GA's yearly
        # PDF of every veto, SD's journals with several letters, OK's yearly page): one whose veto statement ("I am
        # returning House Bill 895", "I have VETOED House Bill 1138", "I VETO HOUSE BILL 308", "I respectfully return to
        # you House Bill 1132") names a bill, never the record's own. (Other bills named in passing, "my veto of House
        # Bill 3006", "SB 28 (2021)", don't count: most messages say "this bill".) FAIL over 2% of a session's, else LOOK.
        def named(t):
            out = set()
            for m in re.finditer(r"(?i:returning|return to you|am vetoing|have vetoed|I (?:hereby )?veto)\s+(?:herewith\s+)?"
                                 r"(?:(House|Senate|Assembly)\s+(Bill|Joint Resolution|File)\s+(?:No\.\s*)?0*(\d+)|"
                                 r"([HSA])\.?\s?([BF]|J\.?R)\.?\s?0*(\d+)\b)", t, re.I):
                if m.group(1):
                    out.add((m.group(1)[0].upper(), m.group(3)))
                else:
                    out.add((m.group(4), m.group(6)))
            return out
        msgs = [r for r in recs if (r.get("vetoMemo") or {}).get("text")]
        wrong = []
        for r in msgs:
            got = named(r["vetoMemo"]["text"])
            own = {(re.match(r"[A-Z]", n).group(0), str(int(re.search(r"\d+", n).group(0))))
                   for n in r["nums"] if re.search(r"\d", n)}
            # (One letter for several bills, "I have decided to veto SENATE BILL 315 ... as well as SENATE BILL 327", NM
            # 2025: fine when the record's own bill is named anywhere.)
            anywhere = {(m.group(1)[0].upper(), m.group(3)) for m in re.finditer(
                r"\b(House|Senate|Assembly)\s+(Bill|Joint Resolution|File)\s+(?:No\.\s*)?0*(\d+)", r["vetoMemo"]["text"], re.I)}
            # (Or abbreviated: NH's one letter for two bills, "I have vetoed HB 1491 and SB 661", 2026.)
            anywhere |= {(m.group(1).upper(), m.group(2)) for m in re.finditer(
                r"\b([HSA])\.?\s?B\.?\s?0*(\d+)\b", r["vetoMemo"]["text"])}
            if got and not got & own and not anywhere & own:
                wrong.append(r["nums"][0])
        if wrong:
            say(state, "FAIL" if len(wrong) > 0.02 * len(msgs) else "LOOK",
                f"{s}: {len(wrong)} of {len(msgs)} veto messages name other bills but never their own (filed under the "
                f"wrong bill?), e.g. {wrong[:4]}")
        # A veto explanation kept under a bill that wasn't vetoed: the DLS publication of 2025 headed HB 1736's "HB 1726."
        # (2026-12-07), so HB 1736 had none and the text went nowhere. Virginia's explanations file (states/va/vetoes.py).
        if state == "va":
            try:
                kept = json.load(open(os.path.join(HERE, "data", "va", f"vetoes_{s}.json"), encoding="utf-8")).get("bills", {})
            except (OSError, ValueError):
                kept = {}
            vetoed_nums = {n for r in recs if r["keyDates"][6] for n in r["nums"]}
            stray = sorted(set(kept) - vetoed_nums)
            if stray and vetoed_nums:
                say(state, "FAIL", f"{s}: {len(stray)} veto explanations kept for bills that weren't vetoed (a misnumbered "
                    f"heading?), e.g. {stray[:4]}")
        # A veto that stood, whose last action reads as an override: NH's SB 434 of 2026, overridden by the Senate and
        # sustained by the House, showed "VETO OVERRIDDEN" (one house's override sorted after the other's sustaining vote).
        def last_line(r):
            acts = [a for v in r["vers"] for a in v["actions"] if a[0] == r["last"]]
            return acts[-1][1] if acts else ""
        # (Only where the history has a sustaining vote: a veto one house overrode and the other never took up stands too.)
        sustained = lambda r: any(re.search(r"\bveto sustained|sustain(?:ed|s)? the (?:governor'?s? )?veto", t, re.I) for v in r["vers"] for _, t in v["actions"])
        stood = [r["nums"][0] for r in recs if r["stage"] == 6 and re.search(r"overrid", last_line(r), re.I)
                 and not re.search(r"sustain|fail|lost|\bnot\b|n't|\bno\b|requires|message", last_line(r), re.I) and sustained(r)]
        if stood:
            say(state, "FAIL", f"{s}: {len(stood)} vetoed bills whose last action reads as an override, e.g. {stood[:4]}")
        # A law whose history ends with the governor holding it: LegiScan's "Passed" status on ten of Maine's 2023-24 bills
        # the governor held until the Legislature ended (LD 1152: "Held by Governor", then "Died Upon Conclusion of the
        # 131st"), a pocket veto. A held law should show a signature, a chapter or an override after the hold.
        held = re.compile(r"held by (?:the )?governor", re.I)
        after = re.compile(r"sign|became law|chapter|overrid|notwithstanding|\bact\b|public law|session law", re.I)
        heldlaw = [r["nums"][0] for r in recs if r["stage"] == 5 and any(
            any(held.search(t) for _, t in v["actions"]) and not any(after.search(t) for _, t in v["actions"][max(i for i, (_, t) in enumerate(v["actions"]) if held.search(t)) + 1:])
            for v in r["vers"])]
        if heldlaw:
            say(state, "LOOK", f"{s}: {len(heldlaw)} laws whose history ends with the governor holding them (a pocket veto?), e.g. {heldlaw[:4]}")
        # Law numbers given twice (NH's history lines: SB 62 and HB 511 of 2025 both "Chapter 39"; the LSRs file's column is
        # right). In one-year sessions a chapter, act or public law number belongs to one bill.
        if getattr(P, "YEARS", 2) == 1:
            twice = [k for k, n in collections.Counter(r["chapter"] for r in recs if r.get("chapter")).items() if n > 1]
            if twice:
                say(state, "LOOK", f"{s}: {len(twice)} law numbers given to two bills, e.g. {twice[:4]}")
        # Dates with a typo in the year (NH's HB 425 of 2025: "03/06/2035"; HB 49 of 2023: "04/13/2022"): far outside the
        # session. (Carried-over bills reach back a year or two; laws are signed and vetoes taken up a year after.)
        years = getattr(P, "YEARS", 2)
        # (P.LATE_LINES: lines that really come years later, Seattle's Clerk retiring bills left open for years.)
        # (A four-year term's files carry into the next (Milwaukee's, YEARS = 5): a file of the term's first months
        # reaches back four years.)
        late = getattr(P, "LATE_LINES", None)
        stray = [r["nums"][0] for r in recs for v in r["vers"] for d, t in v["actions"]
                 if d and re.match(r"\d{4}", str(d)) and not s - max(3, years - 1) <= int(str(d)[:4]) <= s + years + 1
                 and not (late and re.match(late, t))]
        if stray:
            say(state, "FAIL" if len(set(stray)) > 0.005 * len(recs) else "LOOK",
                f"{s}: {len(stray)} history lines dated years from the session, e.g. {sorted(set(stray))[:4]}")
        # Dates in the future: an effective date read as the event's (NH "Chapter 340;eff. 01/01/2027", GA's "Effective
        # Date" lines), a typo in a year (VT H.790 of 2025-26 "February 27, 2027", WV SB 239 of 2023 "2/20/2202"), a
        # source's own future date (MA's session laws). A day's grace for time zones.
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        future = sorted({r["nums"][0] for r in recs if any(str(d)[:10] > tomorrow for d in
                         [r.get("last") or ""] + list(r["keyDates"]) + [d for v in r["vers"] for d, _ in v["actions"] if d])})
        if future:
            say(state, "FAIL", f"{s}: {len(future)} bills with a history line, key date or last action in the future, e.g. {future[:4]}")
        # A year or more after the session's end: a typo or an effective date that's still in the past.
        late_by = f"{s + years}-12-31"
        late = sorted({r["nums"][0] for r in recs for v in r["vers"] for d, _ in v["actions"] if d and tomorrow >= str(d)[:10] > late_by})
        if late:
            say(state, "LOOK", f"{s}: {len(late)} bills with history lines more than a year after the session ended, e.g. {late[:4]}")
        # Titles: blank (NJ's number-only placeholders, NH's HB 8002-8012 of 2024), or with HTML entities left in
        # (PA's "&#8211;"), or with a "?" for a lost apostrophe or okina (HI's "Authority?s", "Hawai?i").
        # (A number with no title and no dates is a placeholder build_data.py leaves out: IL SB 4214 of 2025; one with dates
        # gets a stand-in title there: OH SB 342 of 2023, LOOK.)
        blank = [r["nums"][0] for r in recs if not (r.get("title") or "").strip() and (r.get("first") or r.get("stage"))]
        if blank:
            # (A session that hasn't begun: prefiled bills the legislature has numbered but not yet described, a LOOK while
            # they're a tenth of its bills or fewer. Missouri's Senate listed 12 of 2027's, SB 4 among them, on 2026-12-02
            # with no description on its list or the bill's page; they fill in on later runs.)
            early = s > date.today().year and len(blank) <= 0.1 * len(recs)
            say(state, "FAIL" if len(blank) > 3 and not early else "LOOK",
                f"{s}: {len(blank)} bills with no title{' yet (a session not begun)' if early else ''}, e.g. {blank[:4]}")
        ents = [r["nums"][0] for r in recs if re.search(r"&(?:#\d+|#x[0-9a-f]+|amp|lt|gt|quot|apos|nbsp|ndash|mdash|lsquo|rsquo|ldquo|rdquo|hellip|sect|reg|copy|trade);", (r.get("title") or "") + " " + (r.get("summary") or ""), re.I)]
        if ents:
            say(state, "FAIL", f"{s}: {len(ents)} titles or summaries with HTML entities (&#8211;), e.g. {ents[:4]}")
        qmark = [r["nums"][0] for r in recs if re.search(r"[a-z]\?[a-z]", r.get("title") or "", re.I)]
        if qmark:
            say(state, "LOOK", f"{s}: {len(qmark)} titles with a '?' between letters (a lost apostrophe?), e.g. {qmark[:4]}")
        # A record left over from an earlier session: MO's House exports file the previous year's budget bills under each
        # new year with nothing but the governor's spending restrictions, dated before the session ("Message Received from
        # the Governor, pursuant to Article IV, Section 27", 12/27/2023 in 2024's folder). In a finished session, a bill
        # whose whole history comes before the session's first year is a stray (or a prefiled bill never introduced).
        import datetime as _dt
        if s + years - 1 < _dt.date.today().year:
            before = [r["nums"][0] for r in recs if all(str(d)[:4].isdigit() and int(str(d)[:4]) < s for v in r["vers"] for d, _ in v["actions"] if d)
                      and any(d for v in r["vers"] for d, _ in v["actions"])]
            # Expected (2026-12-03): bills prefiled in the six months before the session (the first line says so) and never
            # introduced, or withdrawn
            # before it (MO's, TN SB 6 of 2023, GA HB 2 and HB 10 of 2023, SC 2023's 500 prefiled and referred in
            # December 2022), and bills carried over from the year before (VA's "Continued to 2025", NH's "Retained in
            # Committee": NH HB 333 of 2024, whose official docket ends with the committee's report of November 2023).
            hist = {r["nums"][0]: [(str(d), t) for v in r["vers"] for d, t in v["actions"] if d] for r in recs}
            carried_over = re.compile(r"Continued to|Retained in Committee|Rereferred to Committee|Carried over", re.I)
            expected = [n for n in before if any(carried_over.search(t) for _, t in hist[n])
                        or min(hist[n])[0] >= f"{s - 1}-07-01" and re.search(r"prefile|filed for introduction", min(hist[n])[1], re.I)]
            odd = [n for n in before if n not in expected]
            if odd:
                say(state, "LOOK", f"{s}: {len(odd)} bills whose whole history comes before the session (left over from an earlier one?), e.g. {odd[:4]}")
        else:
            # A session still to come or under way showing a bill that died before it began: Virginia's 2027 page listed the
            # 443 bills 2026's committees had continued and then "Left in" committee on 2026-11-17 (the owner asked about
            # HB 591, 2026-12-30). Last year's record has them; this year's shouldn't (states/va/convert.py, DIED_BEFORE).
            # (Introduced in an earlier session, every step before this one's year, the last a death: "Left in", died,
            # failed, tabled, stricken, indefinitely postponed, inexpedient to legislate. A bill prefiled for this session
            # starts after July of the year before; one carried over and still alive has no death.)
            DEATH = re.compile(r"^Left in\b|\bdied\b|\bfailed\b|\btabled\b|\bstricken\b|indefinitely|inexpedient", re.I)
            def _steps(r):
                return sorted((str(d), t) for v in r["vers"] for d, t in v["actions"] if d)
            gone = [r["nums"][0] for r in recs for st_ in [_steps(r)] if st_ and st_[0][0] < f"{s - 1}-07-01"
                    and st_[-1][0] < f"{s}-01-01" and DEATH.search(st_[-1][1])]
            if gone:
                say(state, "FAIL" if len(gone) > 5 else "LOOK",
                    f"{s}: {len(gone)} bills that died before the session began are shown in it (carried over and left in committee?), e.g. {gone[:4]}")
        after = [r["nums"][0] for r in recs for v in r["vers"] for i, (d, t) in enumerate(v["actions"])
                 if t == "DELIVERED TO GOVERNOR" and any(d2 == d and re.match(r"PASSED|PLACED ON FLOOR|REFERRED", t2) for d2, t2 in v["actions"][i + 1:])]
        if after:
            say(state, "LOOK", f"{s}: {len(after)} bills with a passage or referral after going to the governor the same day, e.g. {after[:4]}")
        # A list carried onto the next history line (AK's "CROSS SPONSOR(S): TOBIN, ..., GRAY-JACKSON," then "KIEHL, ...";
        # its committee reports' "DP: ..." lists too): a line ending in a comma is half of one.
        cont = [r["nums"][0] for r in recs for v in r["vers"] for _, t in v["actions"] if re.search(r",\s*$", t)]
        if cont:
            say(state, "LOOK", f"{s}: {len(cont)} history lines end in a comma (a list carried onto the next line?), e.g. {sorted(set(cont))[:4]}")
        # Vote lists that don't match their tallies.
        bad = sum(1 for r in recs for v in r["votes"] if sum(1 for _, c in v[6] if c == "N") > v[5])
        if bad:
            say(state, "FAIL", f"{s}: {bad} votes list more noes than their tally")
        # Fewer: a name list split wrongly (WY's "Brown, G, Larson, JT" read as four names, then joined too eagerly).
        few = [r["nums"][0] for r in recs for v in r["votes"] if 0 < sum(1 for _, c in v[6] if c == "N") < v[5]]
        if few:
            say(state, "FAIL" if len(few) > 0.01 * sum(len(r["votes"]) for r in recs) else "LOOK",
                f"{s}: {len(few)} votes list fewer noes than their tally, e.g. {few[:4]}")
        # Names that can't add up: a roll call's yes votes are left out of its list, so its ayes plus the members it names
        # (no, absent, excused, abstaining) can't be more than the house's seats; a list that is (a group read twice, a
        # roll call matched to the wrong vote) would count members who weren't there. And a list that names yes votes
        # ("Y") must name as many as the tally (2026-11-22, when MS, KY, MA, MI and MD floor votes were read from PDFs).
        seats_h = LEGISLATURES.get(state, {}).get("seats", {})
        over = [r["nums"][0] for r in recs for v in r["votes"] if v[1] == "F" and v[6] and seats_h.get(v[0])
                and v[4] + sum(1 for _, c in v[6] if c != "Y") > seats_h[v[0]]]
        if over:
            say(state, "FAIL" if len(over) > 0.005 * max(1, sum(len(r["votes"]) for r in recs)) else "LOOK",
                f"{s}: {len(over)} floor votes whose ayes plus the members they name are more than the house's seats, e.g. {over[:4]}")
        ayes = [r["nums"][0] for r in recs for v in r["votes"] if any(c == "Y" for _, c in v[6]) and sum(1 for _, c in v[6] if c == "Y") != v[4]]
        if ayes:
            say(state, "FAIL", f"{s}: {len(ayes)} votes naming yes votes name a different number than their tally, e.g. {ayes[:4]}")
        # A committee vote that says the opposite of the committee's report: MD's voting record on an unfavorable report
        # counts the yeas for the motion to kill the bill (HB 344 of 2026: 17-0, read at first as "Approved by"). A bill
        # its first committee voted down whose votes there all have more ayes than noes, or one it approved whose votes
        # there all have more noes (2026-11-22).
        ckey = lambda n: re.sub(r"[^a-z]", "", (n or "").lower().replace("and", ""))
        upside = []
        for r in recs:
            if not r.get("firstComms") or r["commFate"] not in ("passed", "defeated"):
                continue
            h, cname = r["firstComms"][0][0], r["firstComms"][0][1]
            cv = [v for v in r["votes"] if v[1] == "C" and v[0] == h and ckey(v[2]) == ckey(cname) and v[4] + v[5]]
            # A bill past its committee whose report was against it is no contradiction where every report goes to the
            # floor: ND's HB 1139 of 2025, "recommended it not pass, 8-5", then passed the House 49-38; NH's "Majority
            # Committee Report: Inexpedient to Legislate ... (Vote 13-12)", which the House then overturned (HB 546 of 2024).
            if r["commFate"] == "passed" and any(re.search(r"not pass|unfavorabl|inexpedient to legislate|negative recommendation", a, re.I) for v in r["vers"] for _, a in v["actions"]):
                continue
            # Voted down, then voted out a later day (Missouri's SB 848 of 2026).
            if cv and r["commFate"] == "passed" and any(
                    str(d)[:10] > max(str(v[3])[:10] for v in cv) and re.match(r"REPORTED|Reported", a)
                    for x in r["vers"] if x["p"][:1] == h for d, a in x["actions"]):
                continue
            if cv and (all(carried(v) for v in cv) if r["commFate"] == "defeated" else all(not carried(v) and v[5] > v[4] for v in cv)):
                upside.append(r["nums"][0])
        if upside:
            with_c = sum(1 for r in recs if any(v[1] == "C" for v in r["votes"]))
            say(state, "FAIL" if len(upside) > 0.01 * max(1, with_c) else "LOOK",
                f"{s}: {len(upside)} bills whose first committee's votes say the opposite of its report (an unfavorable "
                f"report's yeas read as approval?), e.g. {upside[:4]}")
        # A committee voted to report the bill but the record still has it in committee (Congress's "Ordered to be
        # Reported", the markup's last step, whose written report can come months later or never: H.R. 3168 of the 119th
        # read "In committee" on the issue pages; docs/data-traps.md).
        ordered = [r["nums"][0] for r in recs if r["commFate"] == "none" and any(re.search(r"\bOrdered to be Reported", a, re.I) for v in r["vers"] for _, a in v["actions"])]
        if ordered:
            say(state, "FAIL", f"{s}: {len(ordered)} bills a committee ordered reported still count as never out of committee, e.g. {ordered[:4]}")
        # Votes on a day the bill's history has no line for: a roll call matched to the wrong bill or day (KS's override
        # votes filed under HB 2315; a PDF's date read wrongly). Each floor vote should fall on a day of the bill's history.
        fl_all = [(r, v) for r in recs for v in r["votes"] if v[1] == "F" and v[3]]
        # (Within a day: Montana's HB 372 of 2025, voted April 17, entered April 18. A conference report's vote is sometimes
        # only in the roll-call file: Wyoming's "H Adopted HB0014JC002: 42-19", with no line in the bill's actions.)
        def near(r, v):
            at = date.fromisoformat(str(v[3])[:10])
            ds = {str(d)[:10] for x in r["vers"] for d, _ in x["actions"] if d}
            return any((at + timedelta(days=i)).isoformat() in ds for i in (-1, 0, 1))
        nohist = sorted({r["nums"][0] for r, v in fl_all if not re.search(r"conference", v[2] or "", re.I) and not near(r, v)})
        if nohist:
            # (A FAIL over 5%: a day read wrongly for a whole kind of vote. Under it, on 2026-11-22: AK 2023's seven House
            # votes of 2024-05-16 after histories that end earlier, NY 2021's 57 Assembly votes, a few in CA, CO, MT, NH,
            # TX, WA; not looked into.)
            say(state, "FAIL" if len(nohist) > 0.05 * max(1, len({r["nums"][0] for r, _ in fl_all})) else "LOOK",
                f"{s}: {len(nohist)} bills with a floor vote on a day their history has no line for, e.g. {nohist[:4]}")
        # Two names in one roll call tied to the same seat: a surname that meant different members over the session (NE's
        # "Meyer": Glen Meyer until January 2026, then "Meyer, F." and "Meyer, G." for two members).
        dup = [r["nums"][0] for r in recs for v in r["votes"]
               if (ids := [m for m, _ in v[6] if isinstance(m, str) and "?" not in m]) and len(ids) != len(set(ids))]
        if dup:
            say(state, "FAIL" if len(dup) > 0.005 * sum(len(r["votes"]) for r in recs) else "LOOK",
                f"{s}: {len(dup)} votes name one seat twice (a surname tied to the wrong member?), e.g. {dup[:4]}")
        # Two members with no seat named alike in one roll call ("H?Jones" for "JONES, 47TH" and "JONES, 60TH": Georgia
        # 2023 on the runner, without that session's contacts, 2026-12-06): the page keeps one, and its noes fall short.
        dupq = [f"{r['nums'][0]} {v[3]}" for r in recs for v in r["votes"]
                if (qs := [m for m, _ in v[6] if isinstance(m, str) and "?" in m]) and len(qs) != len(set(qs))]
        if dupq:
            say(state, "FAIL" if len(dupq) > 0.002 * sum(len(r["votes"]) for r in recs) else "LOOK",
                f"{s}: {len(dupq)} votes name one unseated member twice (two members with one name?), e.g. {dupq[:4]}")
        # Committee votes counting more members than the committee has: NV's ayes are the members the minutes list as
        # present less those named (2026-11-22), so a members list read wrongly, or a motion tied to another committee's
        # minutes, gives a count above the committee's usual one. (Members away and not named only lower it; a committee
        # that grew mid-session raises it legitimately, so this LOOKs.)
        sizes = {}
        for r in recs:
            for v in r["votes"]:
                if v[1] == "C" and v[6] and "onference" not in (v[2] or ""):
                    sizes.setdefault((v[0], v[2]), []).append(v[4] + sum(1 for _, c in v[6] if c != "Y"))
        big_c = []
        for k, ns in sizes.items():
            usual = max(set(ns), key=ns.count)
            # (A committee that grew, or one whose members changed mid-session, is nearly all of these, read 2026-12-10: only a
            # count well over the usual one, seen at most twice, is left.)
            big_c += [f"{k[0]} {k[1]}: {n} (usually {usual})" for n in ns if n > usual + max(3, usual // 3) and ns.count(n) < 3 and len(ns) > 5]
        if big_c:
            say(state, "LOOK", f"{s}: {len(big_c)} committee votes count more members than their committee usually has, e.g. {big_c[:3]}")
        # A committee's vote on a motion against the bill read as a vote for it: ND's committees vote on "Do Not Pass"
        # (Y for the motion is against the bill; states/nd/convert.py's committee_vote() turns it round, 2026-11-22). A
        # committee vote that carried on the day the history says the committee recommended against the bill, and nothing
        # that day says it recommended for it, shows "Approved by the ... Committee". ("Unfavorable" isn't counted: DE's
        # reports list members' signatures, "1 favorable, 6 on its merits, 1 unfavorable", 85 bills.)
        against = re.compile(r"recommended it not pass|\bdo not pass\b|ought not to pass|inexpedient to legislate", re.I)
        favor = re.compile(r"recommended it pass|\bdo pass\b|ought to pass\b|\bfavorabl|reported it without|\bapproved\b|\badvanced\b", re.I)
        flipped = []
        for r in recs:
            days = collections.defaultdict(list)
            for x in r["vers"]:
                for d, t in x["actions"]:
                    days[str(d)[:10]].append(t)
            for v in r["votes"]:
                ts = days.get(str(v[3])[:10], [])
                if v[1] == "C" and carried(v) and any(against.search(t) for t in ts) and \
                        not any(favor.search(t) and not against.search(t) for t in ts):
                    flipped.append(r["nums"][0])
                    break
        if flipped:
            say(state, "LOOK", f"{s}: {len(flipped)} bills with a committee vote that carried on a day the committee "
                               f"recommended against them (a vote on a motion against the bill?), e.g. {flipped[:4]}")
        # A committee vote that held or set the bill aside read as an approval (2026-12-06, docs/data-traps.md): Virginia's
        # "Continued to next session in Education and Health (15-Y 0-N)" and "Passed by indefinitely" (506 bills),
        # California's "Placed on suspense file" 7-0, Tennessee's "Def. to Summer Study", Montana's tabling, New Jersey's
        # "Not rep.", Oklahoma's "DO NOT PASS": the yeas are for the motion, and the page said "Approved by the ...
        # Committee". Such a vote carries result "H" (and its words, vote[8]: tracker.html's voteDid()). One that carried,
        # with no result, on a day whose lines say the committee held the bill and none says it approved it.
        held = re.compile(r"continued to (?:the )?next session|continued to 20\d\d|passed by indefinitely|\btabled\b|laid on the table|"
                          r"summer study|suspense file|\bnot reported\b|held in committee|held for further study|\bdo not pass\b", re.I)
        approve = re.compile(r"\breported\b(?! (?:adversely|unfavorably))|do pass\b|ought to pass\b|recommended it pass|"
                             r"recommend(?:ed|s)? (?:for )?pass|\bapproved\b|favorabl|released by|\br/favorably", re.I)
        held_bad, nvotes = [], 0
        for r in recs:
            days = collections.defaultdict(list)
            for x in r["vers"]:
                for d, t in x["actions"]:
                    days[str(d)[:10]].append(t)
            for v in r["votes"]:
                nvotes += 1
                ts = days.get(str(v[3])[:10], [])
                if v[1] == "C" and carried(v) and not (len(v) > 7 and v[7]) and any(held.search(t) for t in ts) \
                        and not any(approve.search(t) and not held.search(t) for t in ts):
                    held_bad.append(f"{r['nums'][0]} {v[3]}")
        if held_bad:
            say(state, "FAIL" if len(held_bad) > 0.002 * max(1, nvotes) else "LOOK",
                f"{s}: {len(held_bad)} committee votes that carried on a day the committee held the bill, with no result "
                f"saying so (read as approval?), e.g. {held_bad[:4]}")
        # A bill set aside (the profile's heldAction: "Set aside", "Sent to study") that a committee voted on afterwards
        # (2026-12-11, docs/data-traps.md): Tennessee's HB 308 of 2025, off notice in February and voted down in April,
        # read "Set aside, Feb 12". billfacts.js's endedOf() leaves the label off when the profile's heldUndone matches a
        # later line; a state without one shows these as set aside.
        set_aside = re.compile(r"^(?:taken off notice|assigned to general subcommittee|deferred to summer study|tabled|"
                               r"sent to study|interim study|deferred by the|withdrawn from further)", re.I)
        undone = []
        for r in recs:
            if r.get("stage") != 0:
                continue
            hits = [str(d)[:10] for x in r["vers"] for d, t in x["actions"] if set_aside.search(t or "")]
            if hits and any(v[1] == "C" and str(v[3])[:10] > max(hits) for v in r["votes"]):
                undone.append(r["nums"][0])
        if undone:
            prof = os.path.join(HERE, "states", state, "profile.js")
            has = os.path.exists(prof) and "heldUndone" in open(prof, encoding="utf-8").read()
            say(state, "LOOK", f"{s}: {len(undone)} bills set aside and then voted on in committee "
                               f"({'heldUndone set' if has else 'no heldUndone: shown as set aside?'}), e.g. {undone[:4]}")
        # A floor vote of no ayes and no noes is a voice vote recorded "0-0-75" (Utah's, 2026-12-06: "House floor: 0-0"):
        # its result says so ("VP"/"VF", tracker.html's voteVoice()).
        zero = [r["nums"][0] for r in recs for v in r["votes"] if v[1] in ("F", "C") and v[4] == 0 and v[5] == 0
                and not (len(v) > 7 and str(v[7]).startswith("V"))]
        if zero:
            say(state, "FAIL" if len(zero) > 0.002 * max(1, nvotes) else "LOOK",
                f"{s}: {len(zero)} votes of 0-0 not marked as voice votes, e.g. {zero[:4]}")
        # A vote's result the record states outright, missing: a line that day with the vote's tally that says it failed
        # (Wyoming's "H Failed Introduction 41-21-0-0-0", an introduction needing two-thirds, read "House vote to introduce
        # it: 41-21"; "S Concur:Failed 1-30"), while the vote has no result and more ayes than noes.
        VR = importlib.import_module("states.vote_result")
        unmarked = []
        for r in recs:
            lines = collections.defaultdict(list)
            for x in r["vers"]:
                for d, t in x["actions"]:
                    lines[str(d)[:10]].append(t)
            for v in r["votes"]:
                if not carried(v) or (len(v) > 7 and v[7]):
                    continue
                if VR.says_failed(v, lines.get(str(v[3])[:10], [])):  # (states/vote_result.py)
                    unmarked.append(f"{r['nums'][0]} {v[3]} {v[4]}-{v[5]}")
        if unmarked:
            say(state, "FAIL" if len(unmarked) > 0.002 * max(1, nvotes) else "LOOK",
                f"{s}: {len(unmarked)} votes the record says failed shown as carried, e.g. {unmarked[:4]}")
        # A record joining two bills: a vote on a day only the other bill's history has a line for is that bill's, and says
        # so (vote[9], states/twins.py's of_bill(); History's "SB 534: Continued to next year by ..."). Virginia's HB 11 of
        # 2026 showed SB 534's committee vote as its own (2026-12-06). (Amended versions of one bill, "S123A", are one bill.)
        base = lambda p: re.sub(r"(?<=\d)[A-Z]+$", "", p or "")
        unnamed, njv = [], 0
        for r in recs:
            vs = r["vers"]
            if len({base(x["p"]) for x in vs}) < 2:
                continue
            njv += len(r["votes"])
            # (A day of the other bill's counts when its line there is a vote's: a report, a passage, a vote, not a referral
            # alone; and not when another vote that day already names it, New Mexico's two Judiciary reports of one day.)
            voted = re.compile(r"report|pass|vote|adopt|concur|recommend|approv|fail|tabled|continued|indefinitely", re.I)
            on = [(x["p"], {str(a[0])[:10] for a in x["actions"] if a[0]},
                   {str(a[0])[:10] for a in x["actions"] if a[0] and voted.search(a[1] or "")}) for x in vs]
            # (A committee's vote is the other bill's when that bill's line that day doesn't name another committee:
            # New Mexico's HB 236 of 2024, its House Labor Committee's vote the day SB 87's Finance Committee reported.)
            text_on = {(base(x["p"]), str(a[0])[:10]): (a[1] or "") for x in vs for a in x["actions"] if a[0]}
            def fits(v, other):
                t = text_on.get((other, str(v[3])[:10]), "")
                word = next((w for w in re.split(r"[\s,']+", v[2] or "") if len(w) > 3), "")
                return v[1] != "C" or not re.search(r"\bCommittee\b", t) or not word or word.lower() in t.lower()
            lead_days = {d for p, ds, _ in on if base(p) == base(vs[0]["p"]) for d in ds}
            named = {(str(v[3])[:10], base(v[9])) for v in r["votes"] if len(v) > 9 and v[9]}
            for v in r["votes"]:
                day = str(v[3])[:10]
                others = {base(p) for p, _, vd in on if day in vd and base(p) != base(vs[0]["p"])}
                if day not in lead_days and len(others) == 1 and base(v[9] if len(v) > 9 else "") not in others \
                        and (day, next(iter(others))) not in named and fits(v, next(iter(others))):
                    unnamed.append(f"{r['nums'][0]} {day} ({next(iter(others))})")
        if unnamed:
            # (A FAIL over 2% of joined records' votes: a vote dated a day its own bill's history has no line for, New
            # Mexico's committee reports, looks like the other bill's; a few are that, LOOK.)
            say(state, "FAIL" if len(unnamed) > 0.02 * max(1, njv) else "LOOK",
                f"{s}: {len(unnamed)} votes of a joined record's other bill that don't say whose they are, e.g. {unnamed[:4]}")
        # Committee report signatures counted as a vote: Delaware's "Reported Out of Committee (Judiciary) in House with 9
        # On Its Merits" read "9-0, all members present voted yes" (2026-12-06). Signatures are kind "R" (reportLine()).
        signed = [r["nums"][0] for r in recs for x in r["vers"] for d, t in x["actions"] if re.search(r"\bOn Its Merits\b", t)
                  and any(v[1] == "C" and str(v[3])[:10] == str(d)[:10] for v in r["votes"])]
        if signed:
            say(state, "FAIL", f"{s}: {len(signed)} committee reports' signatures counted as votes, e.g. {sorted(set(signed))[:4]}")
        # Votes put in the wrong house: more ayes and noes than the house has seats (ID's history lines don't name the
        # house, so the converter follows the bill from house to house; WY's roll calls sometimes name the wrong one).
        seats = LEGISLATURES.get(state, {}).get("seats", {})
        big = [r["nums"][0] for r in recs for v in r["votes"] if v[1] == "F" and seats.get(v[0]) and v[4] + v[5] > seats[v[0]]]
        if big:
            say(state, "FAIL", f"{s}: {len(big)} floor votes have more ayes and noes than their house has seats, e.g. {big[:4]}")
        # A house's passage on a day when every floor vote that house took on the bill failed: a motion read as the
        # passage (Arizona's HCR 2038 of 2024, "Passed the Senate" between its 14-15 and 15-14 failures, the motion to
        # reconsider; 2026-12-11). keyDates[1] and [2]: the Senate's and the lower house's passage days. (A LOOK under 1%
        # of the bills: Maine's 5 a session and Nebraska's LB 48A of 2025, first run, not read yet.)
        lost_day = []
        for r in recs:
            kd = r.get("keyDates") or []
            for h, k in (("S", 1), (getattr(P, "LOWER", "A"), 2)):
                for d in (kd[k] if len(kd) > k and isinstance(kd[k], str) else "").split(";"):
                    fv = [v for v in r["votes"] if v[1] == "F" and v[0] == h and str(v[3])[:10] == d[:10]] if d else []
                    if fv and not any((v[7] if len(v) > 7 and v[7] else ("P" if v[4] > v[5] else "F")).endswith("P") for v in fv):
                        lost_day.append(f"{r['nums'][0]} {h} {d[:10]}")
        if lost_day:
            say(state, "FAIL" if len(lost_day) > 0.01 * len(recs) else "LOOK",
                f"{s}: {len(lost_day)} passages on a day when every floor vote in that house failed (a motion read as "
                f"the passage?), e.g. {lost_day[:4]}")
        # Votes that never arrived: CO's download read committee votes first, and about 900 voice votes it couldn't save
        # took every run's time (2026-11-22), so the live site had 1,226 committee votes and no floor vote. A state with
        # roll calls should have a floor vote for most bills that passed a house.
        # (A session with no votes at all counts too when another session of the state has floor votes: CO's 2025.)
        passed = [r for r in recs if r["passedS"] or r["passedA"]]
        if passed and (any(r["votes"] for r in recs) or any(v[1] == "F" for x in loaded.values() for r in x for v in r["votes"])):
            with_floor = sum(1 for r in passed if any(v[1] == "F" for v in r["votes"]))
            share = with_floor / len(passed)
            # (A FAIL needs a sign roll calls exist: committee votes this session, or floor votes on most passed bills in
            # another session. NH and VT pass many bills by voice vote; next year's prefiled session isn't checked.)
            elsewhere = any(sum(1 for r in x if (r["passedS"] or r["passedA"]) and any(v[1] == "F" for v in r["votes"]))
                            >= 0.6 * max(1, sum(1 for r in x if r["passedS"] or r["passedA"])) for k, x in loaded.items() if k != s)
            # (Committee votes are a sign only when the session has no floor votes at all: Massachusetts's committees
            # post every vote by member while its houses pass most bills by voice, 111 of 564 with a roll call in 2025-26.)
            if len(passed) >= 30 and share < 0.2 and s <= date.today().year and \
                    (elsewhere or not with_floor and any(v[1] == "C" for r in recs for v in r["votes"])):
                say(state, "FAIL", f"{s}: only {with_floor} of {len(passed)} bills that passed a house have a floor vote "
                                   f"({sum(1 for r in recs for v in r['votes'] if v[1] == 'C')} committee votes): floor votes missing?")
            elif share < 0.6:
                say(state, "LOOK", f"{s}: {with_floor} of {len(passed)} bills that passed a house have a floor vote")
        # Roll calls without the members' names in one house: PA's Senate floor votes named members on about a third of
        # split votes, the House on nearly all (2026-11-22). A house's split floor votes (ayes and noes both) should name
        # members as often as the other house's.
        split_named = {}
        for h in ("S", getattr(P, "LOWER", "A")):
            fl = [v for r in recs for v in r["votes"] if v[0] == h and v[1] == "F" and v[4] and v[5]]
            if len(fl) >= 20:
                split_named[h] = (sum(1 for v in fl if v[6]) / len(fl), len(fl))
        if len(split_named) == 2:
            (a, na), (b, nb) = split_named.values()
            if max(a, b) >= 0.8 and min(a, b) < 0.5:
                say(state, "FAIL", f"{s}: split floor votes naming members: " +
                    ", ".join(f"{h} {100 * x:.0f}% of {n}" for h, (x, n) in split_named.items()) + " (one house's names missing?)")
            elif min(a, b) < 0.8 and max(a, b) >= 0.5:
                say(state, "LOOK", f"{s}: split floor votes naming members: " +
                    ", ".join(f"{h} {100 * x:.0f}% of {n}" for h, (x, n) in split_named.items()))
        # Roll calls filed under the wrong bill: KS's roll-call records name their bill, and two 2026 Senate line-item override
        # votes on the budget (HB 2513) say HB 2315, a bill that never left committee. Floor votes on a bill that never
        # left committee. (Only a LOOK. WY's budget sessions vote on introducing a bill, two-thirds needed, and the bills that
        # fail never reach a committee; those votes, "vote to introduce it", don't count: HB 18 of 2024, HB 15 of 2026.)
        # A bill that reached the floor and was then sent back (MI HB 4195 of 2025: failed 39-64, then referred to a
        # committee; NH HB 565 of 2023: "Ought to Pass with Amendment ... RC 184-179", then sent to Finance) isn't one.
        floor = re.compile(r"^(?:PLACED ON FLOOR|FAILED|ADVANCED TO (?:SECOND|THIRD) READING|Ought to Pass)", re.I)
        stray = [r["nums"][0] for r in recs if r["stage"] == 0 and r["commFate"] == "none" and not r["passedS"] and not r["passedA"]
                 and any(v[1] == "F" and not re.search(r"introduc", v[2] or "", re.I) for v in r["votes"])
                 and not any(floor.match(t) for v in r["vers"] for _, t in v["actions"])]
        if stray:
            # (A FAIL over 2% of the bills with a floor vote: Kansas's 139 of 2025-26, when its history lines changed form.)
            voted = sum(any(v[1] == "F" for v in r["votes"]) for r in recs)
            say(state, "FAIL" if len(stray) > max(5, 0.02 * voted) else "LOOK",
                f"{s}: {len(stray)} bills that never left committee have floor votes (filed under the wrong bill?), e.g. {stray[:4]}")
        # A lost vote read as a passage: NV's roll-call records say "Passed" for every final passage vote, lost ones too
        # (AB 500 of 2025: 25-17 short of two-thirds, then 20-22). A house shown as passing a bill whose every floor vote
        # there had more noes than ayes.
        low = getattr(P, "LOWER", "A")
        lost = [r["nums"][0] for r in recs for h, flag in (("S", "passedS"), (low, "passedA"))
                if r[flag] and any(v[0] == h and v[1] == "F" for v in r["votes"])
                and all(v[4] < v[5] for v in r["votes"] if v[0] == h and v[1] == "F") and not lost_why(r, h, recs)]
        # (Read in every state on 2026-12-10: lost_why() knows the kinds that aren't errors.)
        if lost:
            say(state, "LOOK", f"{s}: {len(lost)} bills shown as passing a house where every floor vote had more noes than ayes, e.g. {lost[:4]}")
        # A passage read from a line naming the other house: MI's Senate journal notes "PASSED BY HOUSE WITH IMMEDIATE
        # EFFECT" when a House bill arrives, and it was read as the Senate's passage (2026-11-29: 192 House bills of 2023-24
        # and 472 of 2025-26 showed "Passed the Senate"). Bills at stage 2 shown as last passed by a house ("passedIn")
        # where they have no floor vote, while the other house has one that carried. (Only a LOOK under a fifth: Maine's
        # Senate passes most bills without a roll call, and 11 of its 93 of 2023, HLD 1412, had a House roll call that
        # carried but fell short of two-thirds.)
        for h, o in (("S", low), (low, "S")):
            one = [r for r in recs if r["stage"] == 2 and r.get("passedIn") and (r["passedIn"] == "Senate") == (h == "S")]
            wrong = [r["nums"][0] for r in one if not any(v[0] == h and v[1] == "F" for v in r["votes"])
                     and any(v[0] == o and v[1] == "F" and carried(v) for v in r["votes"])]
            if len(wrong) >= 10 and len(wrong) > 0.2 * len(one):
                say(state, "FAIL", f"{s}: {len(wrong)} of {len(one)} bills shown as passed by the {h} have a floor vote only in the "
                                   f"other house (a line naming the other house's passage read as this one's?), e.g. {wrong[:4]}")
            elif wrong and len(wrong) > 0.02 * len(one):
                say(state, "LOOK", f"{s}: {len(wrong)} of {len(one)} bills shown as passed by the {h} have a floor vote only in the other house, e.g. {wrong[:4]}")
        # The same on the passage's own day: MT's current system marks some failed third readings "BILL_CONCURRED" (HB 93 of
        # 2025: 24-26; ties too) after a second reading that passed, so not every vote in the house lost. A "PASSED HOUSE"
        # line whose floor votes that day in that house all had no more ayes than noes.
        lostday = [r["nums"][0] for r in recs for v0 in r["vers"][:1] for d, t in v0["actions"]
                   if re.match(r"PASSED (SENATE|HOUSE|ASSEMBLY)$", t)
                   and (fl := [v for v in r["votes"] if v[1] == "F" and v[3] == d and v[0] == ("S" if t.endswith("SENATE") else low)])
                   and all(v[4] <= v[5] for v in fl)]
        if lostday:
            say(state, "FAIL" if len(lostday) > 0.005 * len(recs) else "LOOK",
                f"{s}: {len(lostday)} passages on a day whose floor votes in that house all had no more ayes than noes, e.g. {lostday[:4]}")
        # Procedural votes read as the bill's own: AL's "Third Reading in House of Origin" line carries the roll call on the
        # bill's Budget Isolation Resolution, taken just before the passage. Bills with two floor votes in one house on one
        # day: up to about a third in CO and VA (passage and a re-passage, a concurrence or an emergency clause the same
        # day); a BIR read as a passage would put nearly every AL bill there.
        twice = [r["nums"][0] for r in recs if r["votes"] and max(collections.Counter((v[0], v[3]) for v in r["votes"] if v[1] == "F").values() or [0]) > 1]
        voted = sum(1 for r in recs if r["votes"])
        if voted and len(twice) > 0.5 * voted:
            say(state, "LOOK", f"{s}: {len(twice)} of {voted} bills with floor votes have two in one house on one day (a procedural vote read as the bill's?), e.g. {twice[:4]}")
        # A substitute's vote written with both names ("Hill(Brown)" in ID's House: Brown sits for Hill; "Coho(Lenney)" in
        # its Senate: Coho sits for Lenney) left as a name: the vote belongs to the member's seat. (TX's "Speaker(C)", the
        # chair's mark, isn't a name.)
        subs = collections.Counter(m for r in recs for v in r["votes"] for m, _ in v[6] if isinstance(m, str) and "?" in m and re.search(r"\([A-Za-z][A-Za-z'’ -]+\)", m))
        if subs:
            say(state, "FAIL", f"{s}: {sum(subs.values())} votes by names with parentheses not tied to a seat, e.g. {subs.most_common(3)}")

    # Sponsors tied to a party, session by session: a session far below the others has a member list that failed to
    # match (AR's 2023-24 members file has one column fewer than 2025-26's, and every member was dropped at first).
    if hasattr(C, "parties"):
        share = {}
        for s, recs in loaded.items():
            named = [r for r in recs if r["vers"][0]["sponsor"] not in ("", "—", "?") and  # members, not committees or "?" (NV 2027's prefiled bills)
                     not re.search(r"Committee|Management|Council|Commission|Caucus|Efficiency|Rules", r["vers"][0]["sponsor"])]
            party = C.parties(s, recs)
            if len(named) >= 20:
                share[s] = sum(1 for r in named if (r["vers"][0]["p"][0], r["vers"][0]["sponsor"]) in party) / len(named)
        low = {s: f"{100 * v:.0f}%" for s, v in share.items() if share and v < 0.5 * max(share.values())}
        # (A FAIL for this year's sessions, the one before and next year's (2026-11-26: Virginia's 2025 and 2027 had none,
        # its past and prefiled sessions reading parties only for the current one; a LOOK didn't stand out). Older ones
        # stay a LOOK: GA, MI and NC 2023.)
        bad = {s: v for s, v in low.items() if s >= date.today().year - 2}
        if bad and max(share.values()) >= 0.8:
            say(state, "FAIL", f"recent sessions whose sponsors mostly have no party (a member list that didn't match?): "
                               f"{bad}, best {100 * max(share.values()):.0f}%")
        elif low:
            say(state, "LOOK", f"sessions whose sponsors mostly have no party (a member list that didn't match?): {low}, "
                               f"best {100 * max(share.values()):.0f}%")

    # Bills by legislators whose sponsors' party badge would be empty (2026-12-06: South Dakota's House bills name their
    # Senate prime sponsor first, keyed by the Senate in its parties(), and 39% of its bills had no badge). A prime sponsor
    # counts when party_of has them under the version's house or, failing that, under one other house only, as
    # build_data.py's party_in() and sponsor_class() read it (keep them alike). Bills whose prime sponsors are committees
    # or the governor's requests are left out, and so are members who are neither D nor R in the contacts files (Alaska's
    # and the District's independents). A LOOK above 10% of the bills by members, a FAIL above 25%: a name spelled one way
    # on the bills and another in the member list, or a house key that doesn't match.
    if hasattr(C, "parties"):
        body = re.compile(r"Committee|Management|Council\b|Commission|Caucus|Efficiency|Rules|request|Governor|Mayor|"
                          r"Chair|Delegation|Department|Board|Office|Task Force|Leadership|Interim", re.I)
        others = set()
        for f in glob.glob(os.path.join(P.DATA, "contacts_*.json")):
            try:
                ppl = json.load(open(f)).get("people", {})
            except (OSError, ValueError):
                continue
            for x in ppl.values():
                if x.get("name") and not re.match(r"(Democrat|Republican)", x.get("party") or "") and x.get("party"):
                    others |= {x["name"], x["name"].split()[-1]}
        for s in sorted(loaded)[-2:]:
            recs = loaded[s]
            party = {k: p for k, p in C.parties(s, recs).items() if p in ("D", "R")}
            if not party:  # (Nebraska's nonpartisan Legislature)
                continue
            byname = collections.defaultdict(dict)
            for (h, n), p in party.items():
                byname[n][h] = p

            def has_party(h, n):
                if (h, n) in party:
                    return True
                return len({p for hh, p in byname.get(n, {}).items() if hh != h}) == 1
            named, missing = 0, collections.Counter()
            for r in recs:
                primes = [(v["p"][0], n) for v in r["vers"]
                          for n in ([v["sponsor"]] + v.get("cosponsors", []))[:max(1, v.get("primes") or 1)]]
                people = [(h, n) for h, n in primes if n and n not in ("—", "?") and not body.search(n)]
                if not people:
                    continue
                if any(has_party(h, n) for h, n in people):
                    named += 1
                elif all(n in others or n.split()[-1] in others for _, n in people):
                    continue
                else:
                    named += 1
                    missing[people[0][1]] += 1
            share = sum(missing.values()) / named if named else 0
            if named >= 50 and share > 0.10:  # (Idaho's 35 bills by members, the rest its committees': too few)
                say(state, "FAIL" if share > 0.25 else "LOOK",
                    f"{s}: {sum(missing.values())} of {named} bills by members ({100 * share:.0f}%) have no D or R prime "
                    f"sponsor in parties() (the rows' party badge empty; a name or house that doesn't match?), e.g. "
                    f"{missing.most_common(5)}")

    # Each session against the state's others (2026-11-26, after Virginia's 2025 laws lost their chapters: its bill list
    # stopped carrying the column, 0 of 721, while 2023, 2024 and 2026 had all): a share far below what another session
    # shows means a reader stopped finding something. A FAIL for recent sessions, a LOOK for older ones (whose sources
    # can be thinner: MT and KS 2023's roll calls).
    def against_others(what, shares, floor=0.8, low=0.5, known=()):
        if not shares:
            return
        best_s = max(shares, key=lambda k: shares[k][0])
        best = shares[best_s][0]
        if best < floor:
            return
        drops = {k: v for k, v in shares.items() if v[0] < low * best}
        for k, (x, n) in sorted(drops.items()):
            say(state, "FAIL" if k >= date.today().year - 2 and k not in known else "LOOK",
                f"{k}: {what} {100 * x:.0f}% of {n}, {best_s} {100 * best:.0f}% of {shares[best_s][1]}")

    laws_ch = {}
    for s, recs in loaded.items():
        laws = [r for r in recs if r["stage"] == 5 and "const" not in r["topics"]]
        if state == "us":  # (a law's number comes days to weeks after the signature, which alone makes it one here: 2027-01-02)
            new = (date.today() - timedelta(days=45)).isoformat()
            laws = [r for r in laws if r.get("chapter") or (r["keyDates"][5] or "") < new]
        if len(laws) >= 20:
            laws_ch[s] = (sum(1 for r in laws if r.get("chapter")) / len(laws), len(laws))
    against_others("laws with a chapter or act number", laws_ch, known=CHAPTER_GAPS.get(state, ()))
    # Laws with no day for the governor's action where the state's other sessions have one for (nearly) every law: VA's
    # HB 329 of 2026 (the governor's recommendations adopted, then only "Acts of Assembly Chapter text") showed
    # "Signed into law · Chapter 1111 ·" with no date (2026-11-28). The per-session LOOK above lists them; this fails a
    # recent session when more than 1% of its laws have none while the state's best session dates 99% or more.
    dated = {}
    for s, recs in loaded.items():
        laws = [r for r in recs if r["stage"] == 5]
        if len(laws) >= 20:
            dated[s] = (sum(1 for r in laws if r["keyDates"][5]) / len(laws), len(laws))
    if dated and max(x for x, _ in dated.values()) >= 0.99:
        for s, (x, n) in sorted(dated.items()):
            if x < 1:
                say(state, "FAIL" if x < 0.99 and s >= date.today().year - 2 else "LOOK",
                    f"{s}: laws with the governor's action's day {100 * x:.1f}% of {n} (other sessions date nearly all)")
    # Split floor votes (ayes and noes both) that name members, house by house: unanimous votes are left out, since a
    # state may list only the members who didn't vote yes (DC: 2025-26's votes were more often unanimous with everyone
    # present, so fewer named anyone at all, 27% against 54%, with every member accounted for).
    for h in sorted({v[0] for recs in loaded.values() for r in recs for v in r["votes"] if v[1] == "F"}):
        named = {}
        for s, recs in loaded.items():
            fl = [v for r in recs for v in r["votes"] if v[0] == h and v[1] == "F" and v[4] and v[5]]
            if len(fl) >= 20:
                named[s] = (sum(1 for v in fl if v[6]) / len(fl), len(fl))
        against_others(f"{h} split floor votes naming members", named, low=0.6)

    # The current session's votes should name seats, not leftover names. Former members are expected: a name missing from its
    # house's last 30 days of roll calls has left (the District's Council, 13 members, lost two at-large members in 2025-26,
    # 12% of its named votes); only names still voting then count toward a FAIL (a member list that fails to match leaves
    # every recent name loose).
    cur = max(loaded)
    who = [m for r in loaded[cur] for v in r["votes"] for m, _ in v[6]]
    loose = [m for m in who if "?" in m]
    if who:
        endday = {}
        for r in loaded[cur]:
            for v in r["votes"]:
                if v[1] == "F":
                    endday[v[0]] = max(endday.get(v[0], ""), v[3])
        still = {m for r in loaded[cur] for v in r["votes"] if v[1] == "F" and endday.get(v[0]) and
                 v[3] >= (date.fromisoformat(endday[v[0]]) - timedelta(days=30)).isoformat() for m, _ in v[6]}
        share = 100 * len(loose) / len(who)
        staying = 100 * sum(1 for m in loose if m in still) / len(who)
        say(state, "FAIL" if staying > 10 else "LOOK", f"{cur}: {share:.1f}% of named votes aren't tied to a seat "
            f"({staying:.1f}% by names still voting in the last 30 days; former members are expected), "
            f"e.g. {collections.Counter(loose).most_common(3)}")

    # A member still voting at the session's end but not tied to a seat: a member list giving someone's district in the office
    # they hold now (SC's lists put Wes Climer, now in Congress, in Senate District "5", shared with Tom Corbin; his seat, 15,
    # looked vacant). Names voting (other than yes) in the house's last four months of roll calls that aren't seats.
    lastday = {}
    for r in loaded[cur]:
        for v in r["votes"]:
            if v[1] == "F":
                lastday[v[0]] = max(lastday.get(v[0], ""), v[3])
    late = collections.Counter(m for r in loaded[cur] for v in r["votes"] if v[1] == "F" and lastday.get(v[0]) and
                               v[3] >= (date.fromisoformat(lastday[v[0]]) - timedelta(days=120)).isoformat()
                               for m, _ in v[6] if isinstance(m, str) and "?" in m)
    if late:
        # (From November of an election year the member lists name the members-elect: members who lost or retired stop
        # being seats: PA's David Maloney (House 130, now Melissa Brewer's), 2026-12-03. Expected then; not before. Virginia,
        # New Jersey, Mississippi and Louisiana elect their legislatures in odd years.)
        last = cur + getattr(P, "YEARS", 2) - 1
        after = date.today() >= date(last, 11, 1) and last % 2 == (1 if state in ("va", "nj", "ms", "la") else 0)
        say(state, "LOOK", f"{cur}: {len(late)} names voting in the last four months of roll calls aren't tied to a seat "
                           + ("(after the election: members who left are expected, a wrong district isn't)" if after
                              else "(a member list's district wrong?)") + f", e.g. {late.most_common(3)}")

    # "What it does" says where it's from, as a sentence: "From the Legislative Reference Bureau's synopsis."
    for path in sorted(glob.glob(os.path.join(P.DATA, "texts_*.json")))[-1:]:
        labels = {v.get("label") for v in json.load(open(path)).values() if v.get("label")}
        odd = sorted(l for l in labels if not re.match(r"From the .*\.$", l))
        if odd:
            say(state, "FAIL", f"{os.path.basename(path)}: source notes not written as 'From the ....': {odd[:3]}")

    # Summary text: encoding, characters lost in the export, paragraphs cut mid-sentence, title-only summaries.
    for path in sorted(glob.glob(os.path.join(P.DATA, "texts_*.json"))):
        entries = json.load(open(path))
        texts = [t for v in entries.values() for t in (v.get("statement"), v.get("fiscal")) if t]
        name = os.path.basename(path)
        # Empty, or a placeholder where the analysis goes (2026-11-22, Oklahoma's staff summaries: "Research Analysis
        # Pending", "Please see previous summary of this measure", "The measure is currently under review"). LOOK: on
        # 2026-11-22 the owner's copies also had Indiana's "None" (about 63 a year), West Virginia's empty HB 4601 and
        # HB 5018 of 2024, Virginia 2024's cut summaries ("Installation") and Pennsylvania's one-word ones, not yet fixed.
        hollow = sorted(n for n, v in entries.items() if "statement" in v and (len((v.get("statement") or "").strip()) < 15 or re.fullmatch(
            r"(?:pending|n/?a|none|tbd|to be (?:completed|determined)|please see (?:the )?previous summary.*|"
            r"the (?:measure|bill) is (?:currently )?under review.*)\.?", (v.get("statement") or "").strip(), re.I)))
        if hollow:
            say(state, "LOOK", f"{name}: {len(hollow)} texts empty or a placeholder (\"Pending\"), e.g. {hollow[:4]}")
        enc = sum(1 for t in texts if re.search("ï¿½|�|â€|Ã©", t))
        lost = sum(1 for t in texts if re.search(r"(?<=[a-z])\?(?=[a-z]+[\s.,;])|(^|\s)\?\s+\d", re.sub(r"\S*[/=]\S*", "", t)))
        # ("…" ends a sentence a lead from a bill's text cut on purpose.)
        cut = sum(1 for t in texts if any(len(p) > 20 and not re.search(r"[.:;?!)\"”\]…]$", p.strip()) for p in t.split("\n")[:-1]))
        title = sum(1 for t in texts if re.fullmatch(r"(?:As proposed, )?(?:C\.S\.)?\S+ amends current law relating to [^.]*\.?", t.strip()))
        if enc:
            say(state, "FAIL", f"{name}: {enc} texts with wrongly decoded characters")
        if lost:
            say(state, "FAIL", f"{name}: {lost} texts with characters lost as \"?\"")
        if title:
            say(state, "FAIL", f"{name}: {title} texts that only repeat the title")
        if texts and cut / len(texts) > 0.05:
            say(state, "LOOK", f"{name}: {100 * cut // len(texts)}% of texts have a paragraph without end punctuation "
                               f"(cut mid-sentence, or real headings and lists)")

    for s, recs in loaded.items():
        path = os.path.join(P.DATA, f"texts_{s}.json")
        T = json.load(open(path)) if os.path.exists(path) else {}
        # (2026-11-23) "What it does" opens with what the bill does: not with the law as it stands ("Under current law,
        # ..." in Wisconsin's and Colorado's analyses, moved after the bill's part by states/lead_first.py), nor with a
        # subject label that repeats the title (Missouri's "Gender transition procedures", Louisiana's "Capital outlay",
        # Hawaii's "Relating to building codes."). The panel's first line is the summary when it isn't the title, else the
        # statement. LOOK over 5% of a session's texts (left: bills whose part about the bill leans on the background,
        # "This bill eliminates that prohibition.", or has no "This bill" sentence).
        from states import lead_first as LF
        firsts = [(r["nums"][0], r.get("summary") if r.get("summary") and r.get("summary") != r["title"]
                   else (T.get(r["nums"][0]) or {}).get("statement") or "", r) for r in recs]
        firsts = [x for x in firsts if x[1]]
        back = [n for n, t, _ in firsts if LF.opens_with_background(t)]
        label = [n for n, t, r in firsts if t == r.get("summary") and (LF.repeats(t, r["title"]) or re.match(r"Relating to [^.;]{1,80}\.(?:\s|$)", t))]
        for what, ns in (("open with the law as it stands (\"Under current law, ...\")", back),
                         ("open with a subject label that repeats the title", label)):
            if firsts and len(ns) > 0.05 * len(firsts):
                say(state, "LOOK", f"{s}: {len(ns)} of {len(firsts)} \"What it does\" texts ({100 * len(ns) // len(firsts)}%) {what}, e.g. {ns[:4]}")
        # (2026-12-03) A "What it does" that says a paragraph twice: Utah's General Description and a Highlighted
        # Provision that only says it again ("This bill amends X." / "Amends X.", HB 396 of 2025). Same paragraph ignoring
        # case, punctuation and a leading "This bill" (states/lead_first.py's para_key(); the panel drops a summary the
        # text repeats, tracker.html's paraKey()). FAIL over 1% of a session's texts, else LOOK with examples.
        stmts = [(n, v.get("statement") or "") for n, v in T.items() if v.get("statement")]
        rep = [n for n, t in stmts if len(ps := t.split("\n")) != len(LF.drop_repeats(ps))]
        if rep:
            say(state, "FAIL" if len(rep) > 0.01 * len(stmts) else "LOOK",
                f"{s}: {len(rep)} of {len(stmts)} \"What it does\" texts say a paragraph twice, e.g. {rep[:5]}")

    # (2026-12-24) A bill's own page (build_data.py's seo_record()) says only its enacting title, "A BILL FOR AN ACT to amend
    # the Indiana Code concerning utilities." / "AN ACT relating to correctional facilities.", when that's the summary and
    # the legislature gives no statement: seo_record() takes the statement when there is one (Indiana's digests, 3,968 of
    # 4,000 pages said only the title). LOOK over 20% of a session's bills: a second source for what they do is worth a look.
    enacting = re.compile(r"(?is)^(?:a bill for )?an act\b[^.]{0,220}\.?$")  # (build_data.py's ENACTING_ONLY)
    for s, recs in loaded.items():
        path = os.path.join(P.DATA, f"texts_{s}.json")
        T = json.load(open(path)) if os.path.exists(path) else {}
        bare = [r["nums"][0] for r in recs if enacting.match((r.get("summary") or "").strip())
                and not any((T.get(x) or {}).get("statement") for x in r["nums"])]
        if recs and len(bare) > 0.2 * len(recs):
            say(state, "LOOK", f"{s}: {len(bare)} of {len(recs)} bill pages say only the enacting title (\"An act relating to ...\"), "
                               f"with no statement of what the bill does, e.g. {bare[:4]}")

    # Laws whose "What it does" describes a placeholder: the summary of the bill as filed, when an amendment rewrote it
    # (Illinois's shell bills: "Makes a technical change"; California's spot bills).
    for s, recs in loaded.items():
        path = os.path.join(P.DATA, f"texts_{s}.json")
        if not os.path.exists(path):
            continue
        T = json.load(open(path))
        laws = [r["nums"][0] for r in recs if r["stage"] == 5]
        found = [n for n in laws if n in T]
        # An amendment's description shown as the bill's (2026-12-10: Pennsylvania's "See amendment language", "This amendment
        # replaces ...", from a committee's roll call on adopting an amendment; about seventy bills of 2023-26).
        amd = [n for n, x in T.items() if re.match(r"(?:This|The|See) amendment\b|(?:Technical|Gut[- ]and[- ]replace) amendment\b", x.get("statement") or "", re.I)]
        if amd:
            say(state, "LOOK", f"{s}: {len(amd)} bills whose summary describes an amendment, e.g. {amd[:4]}")
        # Short ones only: real summaries often also mention "technical changes".
        shell = [n for n in found if len(T[n].get("statement") or "") < 300 and re.search(
            r"technical change in a section|nonsubstantive change|intent of the Legislature to enact legislation", T[n].get("statement") or "", re.I)]
        # (Not "technical changes" alone: Connecticut's technical-revisions acts are real laws, and say so.)
        if found and len(shell) > 0.01 * len(found):
            say(state, "FAIL", f"{s}: {len(shell)} of {len(found)} laws are summarized as placeholders, e.g. {shell[:3]}")
        elif laws and len(found) < 0.5 * len(laws):
            say(state, "LOOK", f"{s}: only {len(found)} of {len(laws)} laws have a summary in {os.path.basename(path)}")
        # A staff summary that only says the title again (2026-11-22, when GA's Daily Reports, AZ's and SC's books were
        # added): every word of it in the bill's title. Texts made from the title by design ("From the bill's official
        # title.") aren't counted. LOOK only: Missouri's titles are its summaries' first sentence (SB 89 of 2025), and on
        # 2026-11-22 the owner's local copies also showed Virginia 2024's summaries cut to a few words ("Installation" for
        # HB 1037), both to look into before this can fail a run.
        tw_ =lambda t: set(re.findall(r"[a-z]{3,}", (t or "").lower())) - {"the", "and", "for", "this", "bill", "act", "that", "with"}
        bytitle = {r["nums"][0]: r["title"] for r in recs}
        echo = [n for n, v in T.items() if n in bytitle and v.get("statement") and "official title" not in (v.get("label") or "")
                and (sw := tw_(re.sub(r"^\W*(?:[HSA]\.?\s?[BRJC]*\.?\s*\d+|(?:House|Senate) Bill \d+)\b", "", v["statement"])))
                and sw <= tw_(bytitle[n])]
        if echo:
            say(state, "LOOK", f"{s}: {len(echo)} summaries only repeat the title's words, e.g. {echo[:4]}")
        # "What it does" that opens with a sentence about the document, not the bill, or keeps a source's bullet marks
        # (2026-12-15: Ohio HB 96's was "This analysis is arranged by state agency in alphabetical order.", SB 1's had
        # "❖"). Google shows the first sentence as the bill page's description.
        # (As the page shows it: build_data.py's bill_texts() drops such sentences with lead_first.py's drop_about_doc();
        # what this finds is a wording that rule doesn't know yet.)
        from states import lead_first as LF_
        about = [n for n, v in T.items() if re.match(r"\W*(This|The) (analysis|summary|bill analysis|final analysis|"
                 r"comparison document|document|report|digest)\b(?! (requires|prohibits|permits|creates|establishes|would))",
                 LF_.drop_about_doc(v.get("statement") or ""), re.I)]
        if about:
            say(state, "FAIL" if len(about) > max(2, 0.002 * len(T)) else "LOOK",
                f"{s}: {len(about)} summaries open with a sentence about the document, e.g. {about[:4]}")
        # (A mark starting its own line is a list the page shows as one: Kansas's supplemental notes' "●" items.)
        # (And Wingdings marks: Ohio's older analyses, 2021 and 2023, had \uf0a7, \uf076, \uf0b7 ..., 2026-12-17.)
        marks = [n for n, v in T.items() if re.search(r"[^\s][ \t]*[❖▪■●◆➢►□\uf0a7\uf0b7\uf076\uf06f\uf0f0\uf07f\uf0e0]", v.get("statement") or "")]
        if marks:
            say(state, "FAIL" if len(marks) > max(2, 0.002 * len(T)) else "LOOK",
                f"{s}: {len(marks)} summaries keep a document's bullet marks inside a line (❖ ▪ ● ...), e.g. {marks[:4]}")
        # Leads quoted from a bill's own text where there's no summary (states/billtext_lead.py, 2026-11-22: WA, AK,
        # MA): none may be only boilerplate (an effective date, severability), longer than 1,200 characters, or the
        # title's words again. FAIL over 1% of them, else LOOK.
        from states import billtext_lead
        leads = [(n, v["statement"]) for n, v in T.items() if (v.get("label") or "").startswith("From the bill's text")]
        bad = collections.defaultdict(list)
        for n, t in leads:
            for p in billtext_lead.problems(t, bytitle.get(n, "")):
                bad[p].append(n)
        for p, ns in sorted(bad.items()):
            say(state, "FAIL" if len(ns) > 0.01 * len(leads) else "LOOK",
                f"{s}: {len(ns)} of {len(leads)} leads from bill texts: {p}, e.g. {ns[:4]}")
        if leads:
            amends = sum(1 for _, t in leads if t.startswith("Amends "))
            say(state, "LOOK", f"{s}: {len(leads)} leads from bill texts ({amends} only name the laws they amend)")
        # A summary of an earlier version that another bill's contents replaced: KS conference reports often put other
        # bills into a bill (HB 2043 of 2025-26: an insurance bill as passed, a property tax law after conference), and the
        # supplemental note describes it before. Laws whose summary shares almost no words with their own title.
        words = lambda t: {w for w in re.findall(r"[a-z]{5,}", (t or "").lower())} - {"would", "provide", "providing", "concerning", "relating", "certain", "requiring", "amend", "amending", "state", "statute", "statutes"}
        byn = {r["nums"][0]: r for r in recs}
        # (Not Pennsylvania: its titles name the statute's sections ("Vehicles: in registration of vehicles, further providing
        # for special plates ...") and its committees write in plain words. All 72 of 2023's read, 2026-12-10.)
        apart = [] if state == "pa" else [n for n in found if (tw := words(byn[n]["title"])) and len(tw) >= 4
                 and len(tw & words((T[n].get("statement") or "")[:3000])) < 0.15 * len(tw)]
        if apart:
            say(state, "LOOK", f"{s}: {len(apart)} of {len(found)} laws' summaries share almost no words with their title "
                               f"(a summary of a version another bill's contents replaced?), e.g. {apart[:4]}")

    # Contacts that lost a field: South Dakota's API emptied the 2026 members' emails and phones after the November
    # election, and Open States' file (Nevada's emails) moved to the members-elect, so the next download's contacts had
    # none (2026-11-22). The current session's and the newest file: each of email or contact form, phone and page link
    # for most members, except what the state's sources don't have (CONTACT_GAPS, each in the state's NOTES.md).
    for path in sorted({os.path.join(P.DATA, f"contacts_{cur}.json")} | set(sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json")))[-1:])):
        if not os.path.exists(path):
            continue
        # (Not members marked "left": their contact details went with them, ND's and PA's at a term's end.)
        people = [p for p in json.load(open(path))["people"].values() if not p.get("left")]
        have = {"email or form": sum(1 for p in people if p.get("email") or p.get("form")),
                "phone": sum(1 for p in people if p.get("phone")), "page": sum(1 for p in people if p.get("url"))}
        # Emails that aren't addresses: a source's typo ("sensayama@capitol.hawaii,gov" in Hawaii's directory, "SL
        # Jones@..." in Alabama's), a contact form's address in the email column (25 Connecticut senators'), a share
        # link read as one ("?body=https..." on Colorado's pages). Each would make a broken "mailto:" link.
        bad = [p.get("email") for p in people if p.get("email") and not re.fullmatch(
            r"[^@\s,;:/<>()]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", p["email"])]
        if bad:
            say(state, "FAIL", f"{os.path.basename(path)}: {len(bad)} emails that aren't addresses, e.g. {bad[:3]}")
        for field, n in have.items():
            if not people or field in CONTACT_GAPS.get(state, ()):
                continue
            if n < 0.5 * len(people):
                say(state, "FAIL", f"{os.path.basename(path)}: {field} for only {n} of {len(people)} legislators")
            elif n < 0.9 * len(people):
                say(state, "LOOK", f"{os.path.basename(path)}: {field} for {n} of {len(people)} legislators")

    # A member list with nobody in it: Connecticut's and Oregon's of 2027, written on January 1 before their sources had
    # the new session, stopped both states' builds (2027-01-01).
    for path in sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json"))):
        if not json.load(open(path)).get("people"):
            say(state, "FAIL", f"{os.path.basename(path)}: no legislators in it (a new year's list written before the source has one?)")

    # Legislators: degrees in names, odd spacing, duplicate phones, missing parties or phones.
    for path in sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json")))[-1:]:
        people = json.load(open(path))["people"]
        deg = [p["name"] for p in people.values() if re.search(r"^(Dr|Rev|Hon)\.\s|\b(M\.D\.|Ph\.D\.|Ed\.D\.|Esq\.?)$|,\s*(MD|PhD|EdD|DDS|DVM|RN)$", p["name"])]
        spaces = [p["name"] for p in people.values() if re.search(r"\s{2,}|\blll\b", p["name"])]
        dup = [p["name"] for p in people.values() if len(p.get("phones") or []) != len({tuple(x) for x in p.get("phones") or []})]
        noparty = [p["name"] for p in people.values() if not p.get("party")]
        nophone = [p["name"] for p in people.values() if not p.get("phone")]
        nomail = [p["name"] for p in people.values() if not (p.get("email") or p.get("form"))]
        nopage = [p["name"] for p in people.values() if not p.get("url")]
        for label, xs in (("names with a degree or title", deg), ("names with odd spacing or \"lll\"", spaces),
                          ("legislators with a phone number twice", dup)):
            if xs:
                say(state, "FAIL", f"{os.path.basename(path)}: {label}: {xs[:4]}")
        if noparty or nophone or nomail or nopage:
            # Every sitting member should have each one wherever an official source has it (2026-11-30): name the gaps,
            # however few, so a new member's missing email or a dead page link gets a look.
            say(state, "LOOK", f"{os.path.basename(path)}: no party {len(noparty)} {noparty[:3]}, no phone {len(nophone)} "
                               f"{nophone[:3]}, no email or form {len(nomail)} {nomail[:3]}, no page {len(nopage)} {nopage[:3]}")
        # Photos on the legislators' pages: the contacts' own, else photos.py's (data/<state>/photos.json).
        import photos
        nophoto = [p["name"] for sid, p in people.items() if not photos.image_of(P.DATA, sid, p)]
        if people and len(nophoto) > 0.2 * len(people):
            say(state, "LOOK", f"{os.path.basename(path)}: only {len(people) - len(nophoto)} of {len(people)} legislators "
                               f"have a photo (initials instead), e.g. no photo for {nophoto[:3]}")
        # A district map that doesn't match the member list (New Hampshire's HouseDistricts.txt still has the 2012 map):
        # every legislator's district is one some place in "Where you live" gives.
        towns = json.load(open(P.TOWNS_PATH)) if os.path.exists(getattr(P, "TOWNS_PATH", "")) else []
        if towns and isinstance(towns[0], list) and len(towns[0]) >= 3:
            # (Members elected at large, the District's Council's district 9, P.AT_LARGE, represent every place; Seattle's
            # two citywide positions, a tuple, (8, 9).)
            have = {"S": set(), "L": set(P.AT_LARGE if isinstance(P.AT_LARGE, (tuple, list, set)) else [P.AT_LARGE]) if hasattr(P, "AT_LARGE") else set()}
            for t in towns:
                for key, i in (("S", 2), ("L", 3 if len(t) > 3 else 2)):
                    have[key] |= {int(d[0]) for d in t[i] if isinstance(d, list) and str(d[0]).isdigit()}
            off = [sid for sid in people if re.match(r"\d+", sid[2:]) and
                   int(re.match(r"\d+", sid[2:]).group()) not in have["S" if sid[0] == "S" else "L"]]
            if off:
                say(state, "FAIL", f"{os.path.basename(P.TOWNS_PATH)}: {len(off)} legislators' districts aren't in any place's list, e.g. {off[:4]}")

    # A label that means a different procedure in different states. "Constitutional amendments" in New York are
    # resolutions that never go to the governor (STATE.amendments in profile.js); in Virginia they're bills that set up
    # the ballot question, which the governor signs. Where the profile says amendments skip the governor, none may reach
    # the governor's desk; elsewhere the tag is only a topic.
    skips = re.search(r"^\s*amendments:\s*true", open(os.path.join(HERE, "states", state, "profile.js")).read(), re.M)
    for s, recs in loaded.items():
        tagged = [r for r in recs if "const" in r["topics"]]
        sent = [r["nums"][0] for r in tagged if r["stage"] >= 4]
        if skips and sent:
            say(state, "FAIL", f"{s}: {len(sent)} constitutional amendments went to the governor, though they skip the governor: {sent[:4]}")
        elif sent:
            say(state, "LOOK", f"{s}: {len(sent)} bills tagged constitutional amendments went to the governor (bills, not the amendments; "
                               f"the page mustn't say they skip the governor): {sent[:3]}")

    # Committee agendas (the newest session's, as build_data.py reads them): every bill named must be a record's number (a
    # number written another way, "HB0005" or "H.B. 5", shows nothing), each entry a committee with its house and a local
    # ISO time. LOOK at the count, so a reader that stops finding meetings mid-session is noticed.
    # (New York has no agendas(): its file, data/agendas_<session>.json from fetch_agendas.py, as build_data.py reads it.)
    ny_file = os.path.join(P.DATA, f"agendas_{max(loaded)}.json") if loaded and not hasattr(C, "agendas") else ""
    if (hasattr(C, "agendas") or os.path.exists(ny_file)) and loaded:
        s = max(loaded)
        try:
            ag = (C.agendas(s) if hasattr(C, "agendas") else json.load(open(ny_file))) or {}
        except Exception as e:  # (a reader that fails here fails the build too)
            ag = {}
            say(state, "FAIL", f"{s}: agendas() failed: {e!r}")
        # An entry's last item may be a dict of its room and video page ({"room": "Capitol 120", "live": "https://..."}:
        # calendar files and "Livestream" links, 2026-12-03): only those keys, strings, the page an https address. Checked
        # here and left out of the checks below. Also the hearing's id where a state's testimony form is addressed by it
        # ("hid", digits: South Dakota, Massachusetts, Illinois, with its committee id "cid"), the committee's testimony address from the notice or the committee's
        # page ("email"), and New Jersey's online Register to Testify form ("reg", on www.njleg.gov).
        odd_x = [(k, e[-1]) for k, es in ag.items() for e in es if isinstance(e, (list, tuple)) and e and isinstance(e[-1], dict)
                 and not (e[-1] and set(e[-1]) <= {"room", "live", "hid", "cid", "email", "reg"} and all(isinstance(x, str) and x for x in e[-1].values())
                          and re.match(r"https://\S+$", e[-1].get("live", "https://x"))
                          and re.fullmatch(r"\d+", e[-1].get("hid", "1")) and re.fullmatch(r"\d+", e[-1].get("cid", "1"))
                          and re.fullmatch(r"https://www\.njleg\.gov/live-proceedings/\S+/register-to-testify", e[-1].get("reg", "https://www.njleg.gov/live-proceedings/x/register-to-testify"))
                          and re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+(,[\w.+-]+@[\w-]+(\.[\w-]+)+)*", e[-1].get("email", "a@b.c")))]
        if odd_x:
            say(state, "FAIL", f"{s}: {len(odd_x)} agenda entries end in a dict that isn't {{room, live, hid, cid, email, reg}}: {odd_x[:3]}")
        # A testimony address whose domain is one letter or two off the domain the state's legislators' addresses use is a
        # typo on the source page (Rhode Island's House Small Business page, "@rillegislature.gov", 2026-12-03): mail to it
        # bounces. (states/committee_emails.py takes only the Legislature's own domain; this catches any state's.)
        import difflib
        doms = set()
        for f in sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json")))[-1:]:
            try:
                doms = {str(p.get("email") or "").rsplit("@", 1)[-1].lower() for p in (json.load(open(f)).get("people") or {}).values() if p.get("email")}
            except (OSError, ValueError, AttributeError):
                pass
        near = sorted({a for es in ag.values() for e in es if isinstance(e, (list, tuple)) and e and isinstance(e[-1], dict)
                       for a in str(e[-1].get("email") or "").split(",") if a
                       for d in [a.rsplit("@", 1)[-1].lower()] if d not in doms
                       and any(difflib.SequenceMatcher(None, d, x).ratio() > 0.9 for x in doms)})
        if near:
            say(state, "FAIL", f"{s}: testimony addresses one or two letters off the legislators' own domain (a typo?): {near[:3]}")
        ag = {k: [list(e[:-1]) if isinstance(e, (list, tuple)) and e and isinstance(e[-1], dict) else e for e in es] for k, es in ag.items()}
        nums = {re.sub(r"(?<=\d)[A-Z]$", "", v["p"]) for r in loaded[s] for v in r["vers"]} | {n for r in loaded[s] for n in r["nums"]}
        stray = sorted(k for k in ag if k not in nums)
        if stray:
            say(state, "FAIL" if len(stray) > max(2, len(ag) // 50) else "LOOK",
                f"{s}: {len(stray)} of {len(ag)} bills on committee agendas aren't records' numbers: {stray[:5]}")
        # (A third item is the meeting's kind: Congress's "markup" or "hearing", or "meets" for a meeting that names no bills,
        # given to every bill in that committee (the Mississippi House), which may have a fourth, a note on the time.)
        # A floor calendar's day (kind "floor") names the house as its committee, "Senate floor" (one of the state's houses),
        # with a fourth item "listed" when the calendar lists bills that can come up that day rather than a vote set for it,
        # or "likely" for a day guessed from the bill's history where no calendar is read (states/floorcal.py's likely()).
        houses = set(getattr(P, "HOUSES", {}).values()) if isinstance(getattr(P, "HOUSES", None), dict) else set()
        try:
            js = open(os.path.join(HERE, "states", state, "profile.js")).read()
            m = re.search(r"houses:\s*\{([^}]*)\}", js)
            houses |= set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
        except OSError:
            pass
        floor_ok = lambda e: (len(e) in (3, 4) and e[2] == "floor" and (len(e) < 4 or e[3] in ("", "listed", "likely"))
                              and re.fullmatch(r"(.+) floor", e[0] or "") and (not houses or e[0][:-6] in houses))
        bad = [(k, e) for k, es in ag.items() for e in es
               if not (isinstance(e, (list, tuple)) and 2 <= len(e) <= 4 and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?", e[1] or "")
                       and (floor_ok(e) if len(e) > 2 and e[2] == "floor" else
                            re.match(r"(?:House|Senate|Assembly|Joint|Legislative|Legislature|Unicameral|Council) \S", e[0] or "")
                            and (len(e) < 3 or e[2] in ("", "markup", "hearing", "meets")) and (len(e) < 4 or e[2] == "meets")))]
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} agenda entries aren't [\"House Committee\", \"YYYY-MM-DDTHH:MM:SS\"(, kind)]"
                               f" or [\"Senate floor\", \"YYYY-MM-DDTHH:MM:SS\", \"floor\"(, \"listed\" or \"likely\")]: {bad[:3]}")
        # Floor calendars: each bill named is a record's number (above); one still in committee in the house whose calendar
        # names it would be a misread (a committee calendar read as the floor's). LOOK at the count.
        flo = {k: [e for e in es if len(e) > 2 and e[2] == "floor"] for k, es in ag.items()}
        flo = {k: es for k, es in flo.items() if es}
        if flo:
            rec_of = {re.sub(r"(?<=\d)[A-Z]$", "", v["p"]): r for r in loaded[s] for v in r["vers"]}
            early = sorted(k for k in flo if k in rec_of and rec_of[k]["stage"] == 0)
            days = {(e[0], e[1][:10]) for es in flo.values() for e in es}
            listed = sum(1 for es in flo.values() if all(len(e) > 3 and e[3] == "listed" for e in es))
            likely = sum(1 for es in flo.values() if all(len(e) > 3 and e[3] == "likely" for e in es))
            # A likely vote (no calendar: the next weekday after the bill's reading) on a weekend, or for a bill past the
            # floor (passed both houses), would be a misread history. (Not in a replay, FLOOR_TODAY: the stages are today's.)
            from datetime import date as _date
            odd = sorted(k for k, es in flo.items() for e in es if len(e) > 3 and e[3] == "likely"
                         and (_date.fromisoformat(e[1][:10]).weekday() >= 5 or (k in rec_of and rec_of[k]["stage"] >= 3 and not os.environ.get("FLOOR_TODAY"))))
            if odd:
                say(state, "FAIL", f"{s}: {len(odd)} likely floor votes on a weekend or for bills past the floor: {odd[:5]}")
            say(state, "LOOK", f"{s}: {len(flo)} bills on {len(days)} house floor calendars"
                               + (f" ({listed} only listed as able to come up, not set for a vote)" if listed else "")
                               + (f" ({likely} likely votes guessed from the bills' histories, no calendar)" if likely else "")
                               + (f"; {len(early)} of them still in committee now: {early[:5]}" if early else ""))
        ag = {k: [e for e in es if not (len(e) > 2 and e[2] == "floor")] for k, es in ag.items()}
        ag = {k: es for k, es in ag.items() if es}
        if ag:
            named = {k: [e for e in es if len(e) < 3 or e[2] != "meets"] for k, es in ag.items()}
            meets = {tuple(e) for es in named.values() for e in es}
            only = {tuple(e) for es in ag.values() for e in es if len(e) > 2 and e[2] == "meets"}
            say(state, "LOOK", f"{s}: {sum(1 for es in named.values() if es)} bills on {len(meets)} upcoming committee meetings' agendas"
                + (f"; {sum(1 for es in ag.values() if any(len(e) > 2 and e[2] == 'meets' for e in es))} bills in committees with"
                   f" {len(only)} meetings that name no bills" if only else ""))

    # Arizona's agendas from the Legislature's web service (2026-12-05; states/az/azleg.py's service_agendas()): the
    # service's answer is kept whole (data/az/azleg/agendas_service.json), so agendas.json must hold every bill of every
    # meeting still ahead that isn't cancelled ("CANCELLED", "NOT MEETING"), at that meeting's day, and nothing from a
    # cancelled one. A slip in the conversion (a renamed committee, a joint meeting, a time read wrong) shows here.
    svc = os.path.join(P.DATA, "azleg", "agendas_service.json")
    if state == "az" and loaded and os.path.exists(svc) and hasattr(C, "agendas"):
        try:
            kept = json.load(open(svc))
            ag = C.agendas(max(loaded)) or {}
        except Exception as e:
            kept, ag = {}, {}
            say(state, "FAIL", f"agendas_service.json or agendas() unreadable: {e!r}")
        today = date.today().isoformat()
        days = lambda b: {e[1][:10] for e in ag.get(b, [])}
        off = lambda m: m["cancelled"] or m["time"].upper().startswith("NOT MEETING")
        ahead = [m for m in kept.get("meetings") or [] if m["day"] >= today and m["day"][:4] == str(max(loaded))]
        missing = sorted({f"{b} {m['day']}" for m in ahead if not off(m) for b, _ in m["bills"] if m["day"] not in days(b)})
        open_days = {(b, m["day"]) for m in ahead if not off(m) for b, _ in m["bills"]}
        stale = sorted({f"{b} {m['day']}" for m in ahead if off(m) for b, _ in m["bills"]
                        if m["day"] in days(b) and (b, m["day"]) not in open_days})
        if missing or stale:
            say(state, "FAIL", f"agendas.json doesn't match the web service's agendas: {len(missing)} bills missing "
                               f"{missing[:5]}, {len(stale)} from cancelled meetings {stale[:5]}")
        else:
            say(state, "LOOK", f"web service agendas (read {kept.get('read', '?')}): {len(ahead)} meetings ahead, "
                               f"{sum(1 for m in ahead if off(m))} cancelled; agendas.json matches")

    # Maine's committee meetings from the Legislature's calendar (2026-12-18; states/me/meetings.py, data/me/meetings.json)
    # and its roll calls from the Legislature's PDFs that Open States' file doesn't have yet (states/me/rollcalls.py, added
    # by openstates_source.py's build() as vote files with "source": "legislature"). A calendar not read for three days
    # keeps showing meetings that may have been cancelled since; a roll call's member not matched to a person (a name
    # written a new way, a new member) shows as a made-up "me:H:Name" voter with no seat.
    if state == "me" and loaded:
        # The bills from the Legislature's own services (states/me/official_source.py, since 2026-12-30): a sitting
        # Legislature's copy not read for two days (the services changed or stopped answering) is a stale record.
        try:
            from states.me import profile as MEP, official_source as MOF
            if MEP.SOURCE == "official":
                for k in MOF.keys():
                    raw = MOF.read_json(MOF.raw_path(k)) or {}
                    m_ = raw.get("_meta") or {}
                    if not raw:
                        say(state, "FAIL", f"{k}: never downloaded from the Legislature's services (states/me/official_source.py): Open States' old copy is shown")
                        continue
                    chk = (m_.get("checked") or "")[:10]
                    if not MOF.sine_die(k) and chk < (date.today() - timedelta(days=2)).isoformat():
                        say(state, "FAIL", f"{k}: the Legislature's services last read {chk or 'never'}: the records are stale")
                    say(state, "LOOK", f"{k}: from the Legislature's services (read {m_.get('checked', '?')}, whole {(m_.get('full') or '?')[:10]}): "
                                       f"{sum(1 for it in (raw.get('items') or {}).values() if it.get('LDNum'))} LDs, "
                                       f"{len(raw.get('rollcalls') or {})} roll calls")
        except Exception as e:
            say(state, "FAIL", f"the Legislature's services' check failed: {e!r}")
        mp = os.path.join(P.DATA, "meetings.json")
        if os.path.exists(mp):
            try:
                mt = json.load(open(mp))
            except ValueError as e:
                mt = {}
                say(state, "FAIL", f"meetings.json unreadable: {e!r}")
            read = (mt.get("read") or "")[:10]
            if read and read < (date.today() - timedelta(days=3)).isoformat():
                say(state, "FAIL", f"the Legislature's calendar was last read {read}: meetings cancelled since still show")
            ahead = [e for e in mt.get("events") or [] if (e.get("FromDateTime") or "")[:10] >= date.today().isoformat()]
            say(state, "LOOK", f"Legislature's calendar (read {mt.get('read', '?')}): {len(ahead)} committee meetings ahead, "
                               f"{sum(1 for e in ahead if e.get('Cancelled') or e.get('Postponed'))} cancelled or postponed")
        try:
            from states.me import openstates_source as MOS
            folders_ = MOS.folders()
            from states.me import profile as MEP
            if MEP.SOURCE == "official":
                from states.me import official_source as MOF
                folders_.update(MOF.folders())
        except Exception:
            folders_ = {}
        for s, f in sorted(folders_.items()):
            ours = [v for v in (json.load(open(x)).get("roll_call") or {} for x in glob.glob(os.path.join(f, "vote", "*.json")))
                    if v.get("source") == "legislature"]
            if not ours:
                continue
            odd = sorted({m["people_id"] for v in ours for m in v.get("votes") or [] if str(m["people_id"]).startswith("me:")})
            if odd:
                say(state, "FAIL", f"{s}: {len(odd)} voters in the Legislature's roll-call PDFs not matched to a member: {odd[:5]}")
            say(state, "LOOK", f"{s}: {len(ours)} roll calls from the Legislature's PDFs that Open States' file doesn't have yet")
    # Hawaii's list of legislators (2026-12-18; states/hi/capitol.py's read_legislators()) keeps a member whose term ended
    # beside the successor ("Term of Office Ended: 02/13/2026"): the members it shows serving are one a seat.
    if state == "hi":
        from states.hi import capitol as HCAP
        serving = HCAP.legislators()
        by_seat = collections.Counter(f"{m['house']}:{m['district']}" for m in serving)
        twice = sorted(s for s, n in by_seat.items() if n > 1)
        if twice:
            say(state, "FAIL", f"the Legislature's list of legislators shows two members serving in {twice[:5]}")
        elif serving:
            say(state, "LOOK", f"the Legislature's list of legislators: {len(serving)} serving of 76 seats "
                               f"(empty: {sorted(set(f'{h}:{d}' for h, n in (('S', 25), ('H', 51)) for d in range(1, n + 1)) - set(by_seat))})")

    # Arizona's documents index from the web service (2026-12-05; states/az/summaries.py's service_index()): the service
    # answers with a log of changes (a re-posted file is a "D" row then an "A" row; rows repeat), reduced to the latest
    # row per bill and address. In "bills": no address twice in a bill or under two bills, none whose latest row is a
    # deletion, every note dated ("HOUSE SUMMARY: 02/04/2026 ...") and every address https://www.azleg.gov/legtext/.
    if state == "az" and loaded:
        dated = re.compile(r"(HOUSE SUMMARY|SENATE FACT SHEET):\s*\d\d/\d\d/\d{4}")
        for s in sorted(loaded):
            idx_path = os.path.join(P.DATA, str(s), "summary_docs.json")
            if not os.path.exists(idx_path):
                continue
            try:
                idx = json.load(open(idx_path))
            except Exception as e:
                say(state, "FAIL", f"{s}: summary_docs.json unreadable: {e!r}")
                continue
            if idx.get("source") != "service":
                continue
            log = idx.get("service") or {}
            gone = {k for k, v in log.items() if v[2] == "D"}
            seen, bad, odd = {}, [], []
            for b, docs in (idx.get("bills") or {}).items():
                urls = [u for _, u in docs]
                if len(urls) != len(set(urls)):
                    bad.append(f"{b}: an address twice")
                for note, u in docs:
                    if u in seen and seen[u] != b:
                        bad.append(f"{u} under {seen[u]} and {b}")
                    seen[u] = b
                    if f"{b} {u}" in gone:
                        bad.append(f"{b}: deleted {u}")
                    if f"{b} {u}" not in log:
                        bad.append(f"{b}: {u} not in the log")
                    if not dated.match(note) or not u.startswith("https://www.azleg.gov/legtext/"):
                        bad.append(f"{b}: {note!r} {u}")
                    # (A year typed with a digit too many, "01/23/20224" on eleven Senate fact sheets of 2024, read as
                    # 2022, 2026-12-18: a note's year is the session's, the one before (prefiling) or the one after.
                    # summaries.py's service_note() gives a note dated outside them the day it was posted; one left is a
                    # typo whose posting day is outside them too ("03/07/2032", "06/19/2022", 2026-12-18): a LOOK for up
                    # to three, a FAIL for more, a sign the reading is wrong.)
                    elif not s - 1 <= int(dated.match(note).group(0)[-4:]) <= s + 1:
                        odd.append(f"{b}: {note!r} dated outside the session")
            if bad or len(odd) > 3:
                say(state, "FAIL", f"{s}: documents index from the web service: {len(bad) + len(odd)} problems {(bad + odd)[:5]}")
            else:
                if odd:
                    say(state, "LOOK", f"{s}: documents index: {len(odd)} notes dated outside the session (a typo in the "
                                       f"Legislature's note, posting day outside it too) {odd}")
                say(state, "LOOK", f"{s}: documents index from the web service (log to {idx.get('log_until', '?')[:10]}): "
                                   f"{len(seen)} documents for {len(idx.get('bills') or {})} bills, {len(gone)} deleted")

    # Arizona's bills and votes from the web service (2026-12-05; states/az/fetch_service.py, built beside apps.azleg.gov's
    # copy): the vote answers are logs ("A" added, "U" updated, "D" deleted, a re-posted roll call D then A, each row its own
    # ID), reduced to the newest row of each roll call. In the built records (legservice/<year>/bills/): no roll call kept
    # from a row a later one replaced or deleted, and no bill with two floor roll calls of the same house, minute and
    # votes (a repeat the reduction missed, e.g. a row whose time was corrected).
    if state == "az" and loaded:
        for s in sorted(loaded):
            base = os.path.join(P.DATA, "legservice", str(s))
            if not os.path.exists(os.path.join(base, "log.json")):
                continue
            try:
                log = json.load(open(os.path.join(base, "log.json")))
            except Exception as e:
                say(state, "FAIL", f"{s}: legservice log.json unreadable: {e!r}")
                continue
            groups = {}
            for part in ("fvotes", "svotes"):
                for r in (log.get(part) or {}).values():
                    k = (part, r.get("Bill"), r.get("CmteID"), r.get("Referral"), r.get("COW_Referral"), r.get("ActionDate"))
                    groups.setdefault(k, []).append(r)
            stale, dropped = set(), set()
            for g in groups.values():
                g.sort(key=lambda r: int(r.get("ID") or 0))
                stale |= {r["ID"] for r in g[:-1]}
                if g[-1].get("Type") == "D":
                    dropped.add(g[-1]["ID"])
            bad, twice = [], []
            for f in glob.glob(os.path.join(base, "bills", "*.json")):
                try:
                    rec = json.load(open(f))
                except ValueError:
                    bad.append(f"{os.path.basename(f)} unreadable")
                    continue
                ids = set(rec.get("votes") or {}) | {c.get("ID") for c in rec.get("committee") or []}
                bad += [f"{rec['detail']['Number']}: roll call {i} " + ("deleted" if i in dropped else "replaced")
                        for i in sorted(ids & (stale | dropped))]
                seen = {}
                for i, rows in (rec.get("votes") or {}).items():
                    # (No house in the key: the same minute and the same members' votes can only be one house's.)
                    k = ((rows[0].get("ReportDate") or "")[:16],tuple(sorted((v.get("MemID"), v.get("Vote")) for v in rows[0].get("Votes") or [])))
                    if k in seen:
                        twice.append(f"{rec['detail']['Number']} {seen[k]}/{i}")
                    seen[k] = i
            if bad or twice:
                say(state, "FAIL", f"{s}: web service bills: {len(bad)} roll calls from replaced or deleted log rows {bad[:5]}, "
                                   f"{len(twice)} repeated roll calls {twice[:5]}")
            else:
                say(state, "LOOK", f"{s}: web service bills (beside apps.azleg.gov's): {len(log.get('fvotes') or {})} floor and "
                                   f"{len(log.get('svotes') or {})} committee roll-call log rows; {len(stale)} replaced rows and "
                                   f"{len(dropped)} deleted roll calls left out")

    # Recordings of past hearings (a converter's videos(), 2026-12-03: "Video" in a bill's history): every bill named a
    # record's number, each entry ["YYYY-MM-DD", "House Committee", "https://..."], none in the future (a committee may be
    # "Special Joint Committee on Initiative Petitions", MA). LOOK at the count.
    if hasattr(C, "videos") and loaded:
        for s in sorted(loaded):
            try:
                vid = C.videos(s) or {}
            except Exception as e:
                say(state, "FAIL", f"{s}: videos() failed: {e!r}")
                continue
            # (A version's letter is dropped, "S1234A" -> "S1234", but a record's own lettered number counts: Nebraska's A
            # bills, build_data.py's named().)
            nums = {re.sub(r"(?<=\d)[A-Z]$", "", v["p"]) for r in loaded[s] for v in r["vers"]} | {n for r in loaded[s] for n in r["nums"]}
            stray = sorted(k for k in vid if k not in nums)
            # A lettered record given its bill's whole list (Nebraska's get_video.php answers LB13A with LB13's).
            copied = sorted(k for k in vid if re.search(r"\d[A-Z]$", k) and len(vid[k]) > 1 and vid[k] == vid.get(k[:-1]))
            if copied:
                say(state, "FAIL", f"{s}: {len(copied)} lettered bills have their bill's whole video list: {copied[:5]}")
            today = date.today().isoformat()
            bad = [(k, e) for k, es in vid.items() for e in es
                   if not (isinstance(e, (list, tuple)) and (len(e) == 3 or (len(e) == 4 and e[3] == "audio"))
                           and re.fullmatch(r"\d{4}-\d\d-\d\d", e[0] or "") and e[0] <= today
                           and re.match(r"(?:(?:Special|Select) )?(?:House|Senate|Assembly|Joint|Legislative|Legislature|Unicameral|Council) \S|Council$", e[1] or "")
                           and re.match(r"https?://\S+$", e[2] or ""))]
            if stray:
                say(state, "FAIL" if len(stray) > max(2, len(vid) // 50) else "LOOK",
                    f"{s}: {len(stray)} of {len(vid)} bills with hearing videos aren't records' numbers: {stray[:5]}")
            if bad:
                say(state, "FAIL", f"{s}: {len(bad)} hearing videos aren't [\"YYYY-MM-DD\", \"House Committee\", \"https://...\"(, \"audio\")] on a past day: {bad[:3]}")
            # A source's "related videos" wider than the bill (Nebraska's get_video.php, 2026-12-03: LB13 had five
            # committees' hearings): bills with hearings in four or more committees of one house (a subcommittee counts as
            # its committee; floor sessions aside; Alaska's and Nevada's bills see three, in two houses). Nebraska's old
            # lists: 64 of 300 bills.
            parent = lambda c: re.sub(r"\s+(?:Subcommittee\b.*|Committee)$", "", c)
            wide = sorted(k for k, es in vid.items()
                          if max(collections.Counter(p.split()[0] for p in {parent(e[1]) for e in es if isinstance(e, (list, tuple))
                                                                 and len(e) > 1 and e[1] and not re.search(r"\bfloor$", e[1])}).values() or [0]) >= 4)
            if wide:
                say(state, "FAIL" if len(wide) > max(3, len(vid) // 10) else "LOOK",
                    f"{s}: {len(wide)} of {len(vid)} bills have hearing videos from four or more committees of one house: {wide[:5]}")
            say(state, "LOOK", f"{s}: {sum(len(es) for es in vid.values())} hearing videos for {len(vid)} bills")

    # Other states' names and rules on this state's pages (settings that fell back to New York's).
    words = r"Albany|Hochul|Heastie|Stewart-Cousins|Kelles|Tompkins|New York State|nysenate|nyassembly"
    pages = [] if state == "ny" else sorted(glob.glob(os.path.join(HERE, "site", P.SITE_DIR, "*.html")))[-1:] + \
        glob.glob(os.path.join(HERE, "_site", P.SITE_DIR, "index.html"))  # the Claude copy, or the public build
    for page in pages:
        html = open(page).read()
        html = re.sub(r"(?s)<script[^>]*>.*?</script>", "", html)  # the code (comments mention other states)
        hits = sorted(set(re.findall(words, html)))
        if hits:
            say(state, "FAIL", f"{os.path.basename(page)}: New York's names on the page: {hits}")


# Override lines: one that carried, one that fell short, in each state's words (lists_pages/billfacts.js's
# OVERRIDE_CARRIED and OVERRIDE_FAILED), and a line's own tally.
OVR_CARRIED = re.compile(r"\boverr?ode\b|^(?:veto )?overridden\b|\bveto (?:was )?overridden\b|\bpassed,? notwithstanding the objections\b|\boverride (?:passed|adopted|carried|successful)\b|\bvoted to override\b", re.I)
OVR_FAILED = re.compile(r"\bfail(?:ed|s)? to override\b|\boverr+ide(?: vote| motion)? failed\b|\bmotion to override (?:the )?(?:governor'?s |president'?s )?veto failed\b|\bveto (?:was |of the governor )?sustained\b|\bsustain(?:ed|s)? (?:the )?(?:governor'?s? )?veto\b|\bfailed of passage\b.*\bover (?:the )?veto\b|\bfailed to (?:pass|become law) notwithstanding\b|\bdid not override\b|override failed\b", re.I)
OVR_TALLY = re.compile(r"(\d+)-Y\s+(\d+)-N|\bAyes:?\s*(\d+),?\s*Nays:?\s*(\d+)|\bYeas?\s*[-=:]?\s*(\d+),?\s*Nays?\s*[-=:]?\s*(\d+)|\bY\s*(\d+)\s+N\s*(\d+)\b|\b(\d+)\s*-\s*(\d+)\b", re.I)


def check_overrides(state, loaded):
    """Veto overrides decided by their counts (2026-12-18, docs/data-traps.md): Congress's H.R. 185, overridden 415-5 in
    the House, was written "The House failed to override the veto" and shown "Veto stands"; Kansas's Senate override of
    26-14 (27 of 40 needed), Virginia's House overrides of 50-46 and Alaska's joint session of 39-20 (40 of 60 needed)
    were shown carried, read from more yeas than nays. FAIL: an override vote whose result (or more yeas than nays) says
    the opposite of its count against the state's rule (states/legislatures.json's override, overrideOf, overrideMore;
    states/vote_result.py's override_results()), and an override line whose own tally says the opposite of its words.
    LOOK: a law over a veto with an override vote the count says fell short (a vote misread as the override?)."""
    VR = importlib.import_module("states.vote_result")
    if not VR.facts(state).get("override"):
        say(state, "FAIL", "no veto override rule in states/legislatures.json")
        return
    lower = next((k for k in VR.facts(state).get("seats") or {} if k != "S"), "H")
    for s, recs in loaded.items():
        wrong, words, short, n = [], [], [], 0
        for r in recs:
            days = VR.day_lines(r)
            got = VR.override_results(r, state, days)
            n += len(VR.override_votes(r, days))
            for i, ok in got.items():
                v = r["votes"][i]
                if ok != carried(v):
                    wrong.append(f"{r['nums'][0]} {v[0]} {str(v[3])[:10]} {v[4]}-{v[5]}" + (f" ({v[7]})" if len(v) > 7 and v[7] else ""))
                elif not ok and r.get("stage") == 5 and not any(o and r["votes"][j][0] == v[0] for j, o in got.items()):
                    short.append(f"{r['nums'][0]} {v[0]} {str(v[3])[:10]} {v[4]}-{v[5]}")
            for d, ts in days.items():
                for t in ts:
                    if not VR.OVERRIDE.search(t) or VR.NOT_OVERRIDE.search(t):
                        continue
                    c, f = bool(OVR_CARRIED.search(t)), bool(OVR_FAILED.search(t))
                    m = OVR_TALLY.search(t)
                    if c == f or not m:
                        continue
                    y, no = [int(x) for x in m.groups() if x is not None][:2]
                    hm = re.search(r"\b(Senate|House|Assembly)\b", t, re.I)
                    h = ("S" if hm.group(1).lower() == "senate" else lower) if hm else \
                        next((v[0] for v in r["votes"] if str(v[3])[:10] == d and v[4] == y and v[5] == no), None)
                    ok = VR.override_count(state, h, y, no)
                    if ok is not None and ok != c:
                        words.append(f"{r['nums'][0]} {d} {y}-{no}: {t[:70]}")
        if wrong:
            say(state, "FAIL", f"{s}: {len(wrong)} of {n} override votes shown carried or failed against their count "
                               f"(states/vote_result.py), e.g. {wrong[:4]}")
        if words:
            say(state, "FAIL", f"{s}: {len(words)} override lines whose own count says the opposite of their words, e.g. {words[:3]}")
        if short:
            say(state, "LOOK", f"{s}: {len(short)} laws over a veto with an override vote the count says fell short, e.g. {short[:4]}")


def check_caps(state, P, C, loaded):
    """Titles written in capitals are shown in sentence case (states/allcaps.py, the owner's 2026-12-04 decision): each
    full session's and light session's titles put through the build's own Fixer; FAIL when a title would still be shown in
    capitals (a new kind the rules miss), LOOK at how many are changed and a few of them."""
    import copy
    import states.allcaps as AC
    import states.light as LH
    sessions = [(s, recs) for s, recs in loaded.items()]
    for s in LH.sessions_on_disk(P.DATA):
        b = LH.read(P.DATA, s)
        if b and b.get("bills"):
            sessions.append((f"light {s}", b["bills"]))
    if not any(AC.needs_fix(r.get(k)) for _, recs in sessions for r in recs for k in ("title", "summary")):
        return
    fx = AC.state_fixer(state, P, C, [r for recs in loaded.values() for r in recs])
    for s, recs in sessions:
        recs = [copy.copy(r) for r in recs if AC.needs_fix(r.get("title")) or AC.needs_fix(r.get("summary"))]
        if not recs:
            continue
        n = AC.fix_records(fx, recs)
        left = [f"{r['nums'][0]} {r['title'][:60]!r}" for r in recs if AC.still_caps(r.get("title"), fx.keep)]
        if left:
            say(state, "FAIL", f"{s}: {len(left)} titles would still be shown in capitals, e.g. {left[:3]}")
        summ = sum("summaryCaps" in r for r in recs)
        ex = [f"{r['titleCaps'][:40]!r} -> {r['title'][:40]!r}" for r in recs if "titleCaps" in r][:2]
        if n or summ:
            say(state, "LOOK", f"{s}: {n} titles and {summ} summaries in capitals rewritten (sentence case, or the state's own Title Case)" + (f", e.g. {'; '.join(ex)}" if ex else ""))


# A name that starts with its suffix: "Jr. Donald S. Beyer" (Congress's official "Donald S. Beyer, Jr." turned round as if
# it were "Last, First"; 2026-12-09). The suffix goes last, without a comma: "Donald S. Beyer Jr." (states/us/convert.py's
# plain_name()).
SUFFIX_FIRST = re.compile(r"^(?:(?:Jr|Sr)\.?|II|III|IV)\s")


def check_specials(state, loaded):
    """Special sessions' bills (docs/features.md): the page reads the session from the number ("HBXC1"), the statistics
    from the record's xs; FAIL where one says so and the other doesn't (an ordinary number that happens to look like one)."""
    for s, recs in loaded.items():
        bad = [r["nums"][0] for r in recs if any(bool(re.match(r"[A-Z]{2,}X[A-I]\d+$", n)) != bool(r.get("xs")) for n in r["nums"])]
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} bills whose number and xs (special session) disagree, e.g. {bad[:4]}")


def check_name_suffix(state, loaded):
    """Sponsors and co-sponsors whose name starts with a suffix (Jr., Sr., II, III, IV), in the full sessions and the light
    files as the build reads them (states/light.py's read()): FAIL."""
    import states.light as LH
    P = importlib.import_module(f"states.{state}.profile")
    sessions = list(loaded.items())
    for s in LH.sessions_on_disk(P.DATA):
        b = LH.read(P.DATA, s)
        if b and b.get("bills"):
            sessions.append((f"light {s}", b["bills"]))
    for s, recs in sessions:
        bad = set()
        for r in recs:
            for v in r.get("vers") or []:
                for nm in [v.get("sponsor"), *(v.get("cosponsors") or []), *[x.get("name") for x in (v.get("also") or []) + (v.get("floor") or []) if isinstance(x, dict)]]:
                    if isinstance(nm, str) and SUFFIX_FIRST.match(nm):
                        bad.add(nm)
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} names start with their suffix (write it last: \"Donald S. Beyer Jr.\"), e.g. {sorted(bad)[:4]}")


def check_sitting_names(state, P, loaded):
    """Roll-call names left as text ("H?Stephanie Stahl-Hamilton") that are a member the session's contacts file seats in that
    house, the name written another way: Arizona's apps.azleg.gov writes "Stahl-Hamilton", Open States' people data "Stahl
    Hamilton" (2026-12-18). The vote then doesn't show on the member's page or count in their record: FAIL."""
    files = sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json")))
    if not files:
        return
    norm = lambda n: " ".join(w for w in re.sub(r"[^a-z]+", " ", unicodedata.normalize("NFKD", n or "").encode(
        "ascii", "ignore").decode().lower()).split() if w not in ("jr", "sr", "ii", "iii", "iv"))
    newest = max(loaded) if loaded else None
    for s, recs in loaded.items():
        # (The session's own contacts file only: another year's members are other seats, Maine's 2023 roll calls against
        # its 2027 members, New Hampshire's 2026 against its 2027.)
        path = os.path.join(P.DATA, f"contacts_{s}.json")
        if not os.path.exists(path):
            continue
        c = json.load(open(path))
        # (A file written after the session's term, of_its_time(), lists the members of its writing, and a converter
        # that ties no voter of that session to a seat leaves them as names on purpose: Tennessee's, Maine's and the
        # District's 2023 files, written in November 2026, 2026-12-18. A session with any seated voter is still checked.)
        from states.legiscan_convert import of_its_time
        if s != newest and not of_its_time(c, s, getattr(P, "YEARS", 2)) and not any(
                ":" in m for r in recs for v in r.get("votes") or [] if v[1] == "F" for m, _ in v[6] or [] if isinstance(m, str)):
            continue
        seated = {(seat[:1], norm(p.get("name"))) for seat, p in c["people"].items() if not p.get("left")}
        loose = collections.Counter(m for r in recs for v in r.get("votes") or [] if v[1] == "F"
                                    for m, _ in v[6] or [] if isinstance(m, str) and m[1:2] == "?" and (m[:1], norm(m[2:])) in seated)
        if loose:
            say(state, "FAIL", f"{s}: {sum(loose.values())} floor votes by members of its contacts file left as names, not seats "
                               f"(a name written another way?), e.g. {loose.most_common(3)}")


def check_stale_floor(state, P, loaded):
    """Bills of the newest session a committee approved (stage 1, waiting for the floor) with no step for over 18 months: a
    vote the source recorded somewhere else? Chicago's Clerk renumbered items in June 2023 and put the Council's vote on
    the new record only: 51 old copies read "Recommended to Pass" for three years, though the Journal has all 51 passed
    (states/chi/convert.py's all_matters(), 2026-12-25). LOOK: some bills do wait that long."""
    if not loaded:
        return
    from datetime import date, timedelta
    s = max(loaded)
    cut = (date.today() - timedelta(days=548)).isoformat()
    # (Not one whose status says it failed or died: Chicago's speed-limit ordinance, failed in the Council 2025-02-19.)
    dead = re.compile(r"fail|died|dead|killed|withdrawn|tabled|vetoed", re.I)
    old = [r["nums"][0] for r in loaded[s] if r.get("stage") == 1 and (r.get("last") or "9999") < cut
           and not any(dead.search(v.get("statusDesc") or "") for v in r.get("vers") or [])]
    if old:
        say(state, "LOOK", f"{s}: {len(old)} bills approved by a committee with no step since {cut} (a vote recorded elsewhere?), e.g. {old[:5]}")


def check_sponsor_spellings(state, P, loaded):
    """A sitting member whose bills this session come under two spellings of their name: the page matches their bills by
    one (build_data.py's api_names(), the commonest), so the other's are missing from their header, Topics and co-sponsors.
    Chicago's Clerk made Walter Burnett a second record in 2025, "Walter Burnett Jr." then "Walter R. Burnett": 66 of his
    112 ordinances counted (2026-12-25). Matched by house and first and last name, suffixes and middle names left out. LOOK:
    the build now gives each the commonest spelling (build_data.py's one_spelling()); the line says where it does."""
    if not loaded:
        return
    s = max(loaded)
    path = os.path.join(P.DATA, f"contacts_{s}.json")
    if not os.path.exists(path):
        return
    norm = lambda n: [w for w in re.sub(r"[^a-z]+", " ", unicodedata.normalize("NFKD", n or "").encode(
        "ascii", "ignore").decode().lower()).split() if w not in ("jr", "sr", "ii", "iii", "iv")]
    key = lambda n: (lambda w: (w[0], w[-1]) if len(w) > 1 else None)(norm(n))
    people = json.load(open(path)).get("people") or {}
    seated = collections.Counter((seat[:1], key(p.get("name"))) for seat, p in people.items() if not p.get("left") and key(p.get("name")))
    names = collections.defaultdict(collections.Counter)
    for r in loaded[s]:
        for v in r.get("vers") or []:
            nm = v.get("sponsor")
            if isinstance(nm, str) and v.get("p") and (v["p"][:1], key(nm)) in seated and seated[(v["p"][:1], key(nm))] == 1:
                names[(v["p"][:1], key(nm))][nm] += 1
    two = {k: c for k, c in names.items() if len(c) > 1}
    if two:
        ex = [dict(c.most_common()) for c in list(two.values())[:3]]
        say(state, "LOOK", f"{s}: {len(two)} sitting members' bills come under two spellings of their name (the build gives each the commonest: build_data.py's one_spelling()), e.g. {ex}")


def check_vacant(state):
    """Nobody in a seat marked vacant is listed as a member (test/vacant_check.py; 2026-12-11)."""
    import importlib, importlib.util
    spec = importlib.util.spec_from_file_location("vacant_check", os.path.join(HERE, "test", "vacant_check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for m in mod.problems(state, importlib.import_module(f"states.{state}.profile")):
        say(state, "FAIL", m)


def check_rules(state):
    """A place's agency rules (data/<st>/rules.json: states/registers/, tools/rules.py): no page's running head in a
    notice's words ("NYS Register/December 30, 2026", "Rule Making Activities"), which once became two open rules'
    deadline and closed them; no rule both open and closed; no deadline on or before the notice's day (2026-12-31)."""
    try:
        d = json.load(open(os.path.join(HERE, "data", state, "rules.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return
    heads = re.compile(r"NYS Register/[A-Z][a-z]+ \d{1,2}, \d{4}|Rule Making Activities")
    rs, shut = d.get("rules") or [], d.get("closed") or []
    bad = [f'{r.get("doc")} ({k})' for r in rs + shut for k, v in r.items() if isinstance(v, str) and heads.search(v)]
    if bad:
        say(state, "FAIL", f"rules: a page's running head in {len(bad)} notice field(s): {', '.join(bad[:5])}")
    both = sorted({r.get("doc") for r in rs} & {r.get("doc") for r in shut})
    if both:
        say(state, "FAIL", f"rules: {len(both)} rule(s) both open and closed: {', '.join(both[:5])}")
    early = [r.get("doc") for r in rs + shut if r.get("due") and r.get("published") and r["due"] <= r["published"]]
    if early:
        say(state, "FAIL", f"rules: {len(early)} deadline(s) on or before the notice: {', '.join(early[:5])}")


def check_balance(state):
    """The balance of power (balance.py): every built state has its legislature in states/legislatures.json and a member
    list, and each chamber's party counts and vacancies add up to its seats."""
    sys.path.insert(0, HERE)
    import balance
    if state not in balance.table():
        say(state, "FAIL", "not in states/legislatures.json (seats, veto override, governor)")
        return
    b = balance.current(state)
    if not b:
        say(state, "FAIL", "no member list for the balance of power")
        return
    for c, ch in b["chambers"].items():
        if ch["vacant"] < 0:
            say(state, "FAIL", f"{c}: {sum(ch['parties'].values())} members for {ch['seats']} seats")
        elif ch["vacant"] > 0.05 * ch["seats"]:
            say(state, "LOOK", f"{c}: {ch['vacant']} of {ch['seats']} seats vacant (a stale member list?)")
        if "?" in ch["parties"]:
            say(state, "FAIL", f"{c}: {ch['parties']['?']} members with no party")
    say(state, "LOOK", "balance: " + " | ".join(f"{c} " + "-".join(f"{k}{v}" for k, v in ch["parties"].items())
                                               + (f" +{ch['vacant']} vacant" if ch["vacant"] else "")
                                               + (" (can override)" if ch["canOverride"] else "")
                                               for c, ch in b["chambers"].items()) + f" | governor {b['governor'][1]}")


def chapters_line(recs):
    """Where identical House and Senate bills are one record (states/twins.py: Virginia's, 2026-11-26; Texas, Maryland,
    Florida and Alabama, 2026-11-29): a law here that is two laws in the state's own totals ("twinLaws"), and a veto that is
    two ("twinVetoes"). The laws plus those second chapters are the session's chapters, which Virginia, Maryland and Texas
    number from 1: they should match the highest chapter number."""
    twin = sum(r.get("twinLaws") or 0 for r in recs)
    vetoes = sum(r.get("twinVetoes") or 0 for r in recs)
    if not twin and not vetoes:
        return ""
    laws = sum(1 for r in recs if r["stage"] == 5)
    num = lambda c: int(c) if isinstance(c, int) or (isinstance(c, str) and c.isdigit()) else 0
    top = max([int(m.group(1)) for r in recs for v in r["vers"] for a in v.get("actions") or []
               if (m := re.search(r"CHAP\.?\s*0*(\d+)", str(a[1])))] + [num(r.get(k)) for r in recs for k in ("chapter", "chapter2")])
    out = f"; {laws} laws + {twin} passed twice (identical House and Senate bills, one record) = {laws + twin} chapters; highest chapter number {top}"
    if vetoes:
        vetoed = sum(1 for r in recs if r["stage"] == 6)
        out += f"; vetoes {vetoed} + {vetoes} vetoed twice = {vetoed + vetoes}"
    return out


def check_twins(state, loaded):
    """Identical House and Senate bills made one record (states/twins.py): what the converter paired (LOOK, with the links
    that didn't pair: a companion the other bill doesn't name back, a bill named as companion of several, a pair left apart
    because both passed both houses and their outcomes or words differ), and what can't be right (FAIL): a record joining
    two bills of one house, or a number in two records."""
    from states import twins as TW
    for s, recs in loaded.items():
        paired = [r for r in recs if "twinLaws" in r]
        st = TW.STATS.get((state, s))
        if not paired and not st:
            continue
        both = sum(r.get("twinLaws") or 0 for r in paired)
        say(state, "LOOK", f"{s}: {len(paired)} pairs of identical House and Senate bills as one record ({both} both became "
                           f"law, {sum(r.get('twinVetoes') or 0 for r in paired)} both vetoed)"
                           + (f"; converter: {st}" if st else ""))
        # (Every number of one house. Not "fewer houses than numbers": an Iowa record is already a chain of one house's
        # numbers, HF 130 renumbered HF 581, before its companion joins it.)
        same = [r["nums"] for r in paired if len({n[0] for n in r["nums"]}) < 2]
        if same:
            say(state, "FAIL", f"{s}: {len(same)} paired records joining bills of one house, e.g. {same[:4]}")
        count = collections.Counter(n for r in recs for n in r["nums"])
        twice = sorted(n for n, c in count.items() if c > 1)
        if twice:
            say(state, "FAIL", f"{s}: {len(twice)} bill numbers in two records, e.g. {twice[:6]}")


def check_legistar_links(state, loaded):
    """A Legistar bill page's address isn't the API's MatterId (LegislationDetail.aspx?ID=<MatterId> answers "Invalid
    parameters!"): the links go through gateway.aspx?M=L&ID=<MatterId>, which forwards to the page. New York City's and
    Seattle's every main link was dead until 2026-12-24 (docs/data-traps.md)."""
    for s, recs in loaded.items():
        bad = [r["nums"][0] for r in recs for v in r.get("vers") or [] if re.search(r"legistar[^\s\"]*/LegislationDetail\.aspx\?ID=", v.get("link") or "")]
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} bills link LegislationDetail.aspx?ID= on Legistar (the API's id isn't the page's), e.g. {bad[:4]}")


def check_stalled_pairs(state, loaded):
    """A joined record (twins, same-as, companions: states/twins.py, New York's and New Jersey's groups, LegiScan's
    companions, Congress's identical bills) counts as passed both houses only where one of its bills did (the owner,
    2026-12-05; docs/data-traps.md). Each version's own passages are its "passes" ("S", "A", "SA"), written where records
    are joined. FAIL: a record whose versions each passed only their own house with both passage flags or stage 3 and
    over, or such a record not marked "stalledPair" (the panel's line), or one marked that a bill did pass both. LOOK:
    how many such pairs, with examples, to read; and joined records with both flags but no versions' passages to say
    which bill passed what (light files written before 2026-12-05)."""
    for s, recs in loaded.items():
        stalled, counted, unmarked, wrong, unknown = [], [], [], [], []
        for r in recs:
            vers = r.get("vers") or []
            both = (r.get("stage") or 0) >= 3 or bool(r.get("passedS") and r.get("passedA"))
            if len(vers) < 2:
                continue
            if not all("passes" in v for v in vers):
                if both and (r.get("stage") or 0) < 3 and not r.get("differ") and len({v["p"][0] for v in vers}) > 1:
                    unknown.append(r["nums"][0])
                continue
            ps = [v["passes"] or "" for v in vers]
            split = set("".join(ps)) >= {"S", "A"} and "SA" not in ps
            if split:
                stalled.append(" / ".join(r["nums"][:2]))
                if both:
                    counted.append(r["nums"][0])
                if not r.get("stalledPair"):
                    unmarked.append(r["nums"][0])
            elif r.get("stalledPair"):
                wrong.append(r["nums"][0])
        if stalled:
            say(state, "LOOK", f"{s}: {len(stalled)} joined records each house passed only its own copy of (passed one house), "
                               f"e.g. {stalled[:4]}")
        if counted:
            say(state, "FAIL", f"{s}: {len(counted)} joined records count as passed both houses though no one bill passed both, "
                               f"e.g. {counted[:4]}")
        if unmarked:
            say(state, "FAIL", f"{s}: {len(unmarked)} joined records each house passed only its own copy of, not marked "
                               f"stalledPair (the panel's line), e.g. {unmarked[:4]}")
        if wrong:
            say(state, "FAIL", f"{s}: {len(wrong)} records marked stalledPair though one bill passed both houses, e.g. {wrong[:4]}")
        if unknown:
            say(state, "LOOK", f"{s}: {len(unknown)} joined records with both passage flags short of both houses, no versions' "
                               f"passages to tell one bill's (passed in different versions?), e.g. {unknown[:4]}")




def stalled_rows(state, s, recs):
    """Each stalled pair (a joined record each house passed only its own copy of) as its panel shows it: test/
    stalled_check.js runs tracker.html's stalledNote() and stalledLanes() on it. Each row: {nums, facts, line, lanes,
    lead/other: [[day, line], ...] (each copy's history), why: {mark: [[day, line], ...]}, bad: [problems]}: what the
    line and the road claim, held against the copies' own histories (states/roadfacts.py's copy_facts())."""
    import subprocess
    from states import roadfacts as RF
    pairs = [r for r in recs if r.get("stalledPair")]
    if not pairs:
        return []
    profile = open(os.path.join(HERE, "states", state, "profile.js"), encoding="utf-8").read()
    bills = [{"n": r["nums"], "stage": r["stage"], "stalledPair": r["stalledPair"],
              "vers": [{"p": v["p"], "actions": [[str(a[0])[:10], a[1]] for a in v.get("actions") or []]} for v in r["vers"]]}
             for r in pairs]
    run = subprocess.run(["node", os.path.join(HERE, "test", "stalled_check.js")], capture_output=True, text=True,
                         input=json.dumps({"profile": profile, "session": s, "bills": bills}))
    shown = json.loads(run.stdout) if run.returncode == 0 and run.stdout.strip() else None
    rows = []
    for i, r in enumerate(pairs):
        F, bad, why = r["stalledPair"], [], {}
        row = {"nums": r["nums"], "facts": F, "why": why, "bad": bad}
        if not isinstance(F, list) or len(F) != 2:
            bad.append("no facts for the panel (stalledPair is not two copies' facts)")
            rows.append(row)
            continue
        acts = {v["p"]: sorted(([str(a[0])[:10], a[1]] for a in v.get("actions") or []), key=lambda a: a[0]) for v in r["vers"]}
        row["hist"] = acts
        lead, other = F
        if r["vers"][0]["p"] != lead[0]:
            bad.append(f"the lead's facts are {lead[0]}'s, the record leads with {r['vers'][0]['p']}")
        # Each copy's passages, its reset and its report, as its own history has them.
        for c in F:
            h = acts.get(c[0])
            if h is None:
                bad.append(f"{c[0]}: no such version in the record")
                continue
            last = c[2][-1] if c[2] else ""
            lines = [a for a in h if a[0] == last and RF.PASSED.search(a[1] or "") and not RF.NOT_PASSED.search(a[1] or "")]
            if not last or not lines:
                bad.append(f"{c[0]}: its passage of {last or '(none)'} isn't in its history")
            why[f"{c[0]} passed its own house"] = lines
            if c[3]:
                rl = [a for a in h if a[0] == c[3]]
                if not rl:
                    bad.append(f"{c[0]}: its reset of {c[3]} isn't in its history")
                why[f"{c[0]} reset"] = rl
            if c[4]:
                if c[4][:2] not in [list(a) for a in h]:
                    bad.append(f"{c[0]}: its committee report {c[4]} isn't in its history")
                why[f"{c[0]} reported in the other house"] = [c[4]]
            if len(c) > 6 and c[6]:
                if c[6] not in [list(a) for a in h]:
                    bad.append(f"{c[0]}: its referral {c[6]} isn't in its history")
                why[f"{c[0]} referred in the other house"] = [c[6]]
        # The line and the lanes the page draws.
        sh = shown[i] if shown and i < len(shown) else None
        if not sh:
            bad.append(f"test/stalled_check.js failed: {run.stderr.strip()[-200:]}")
            rows.append(row)
            continue
        row["line"], row["lanes"] = sh["text"], sh["lanes"]
        from datetime import date as _d
        fmt = lambda d: _d.fromisoformat(d).strftime("%b %-d, %Y")
        for c in F:
            if c[2] and fmt(c[2][-1]) not in sh["text"]:
                bad.append(f"the line doesn't give {c[0]}'s passage day ({c[2][-1]})")
        # "Neither house voted on the other's copy": no floor vote in the record on a day neither copy passed, in a
        # house that copy isn't from... checked as: no floor vote in a house on a day that house's copy didn't pass.
        # (Since 2026-12-07 said from the lead's side: "..., but the Senate never voted on it.")
        if "Neither house voted" in sh["text"] or "never voted on it" in sh["text"]:
            # (A vote in a house up to that house's copy's last passage is that copy's own: South Carolina's second
            # reading the day before third. One after it is on the other copy, or another vote on it: either way the line
            # mustn't say none.)
            last = {("S" if c[1] == "S" else "A"): (c[2][-1] if c[2] else "") for c in F}
            stray = [v for v in r.get("votes") or [] if v[1] == "F" and str(v[3])[:10] > last["S" if v[0] == "S" else "A"]]
            if stray:
                bad.append(f"says neither house voted on the other's copy, but floor votes on {[(v[0], str(v[3])[:10], v[4], v[5]) for v in stray[:3]]}")
        own = "S" if lead[1] == "S" else None
        for ln in sh["lanes"]:
            mine = (ln["h"] == "S") == (lead[1] == "S")
            last = lead[2][-1] if lead[2] else ""
            counts = bool(last) and not (lead[3] and last <= lead[3])
            if ln["floor"] == "done" and not (mine and counts):
                bad.append(f"lane {ln['h']}: Floor ✓ without a counting passage of {lead[0]} there")
            if ln["comm"] == "done" and not mine and not (lead[4] and not lead[4][2:]):
                bad.append(f"lane {ln['h']}: Committee ✓ without a report of {lead[0]} there")
            if ln["comm"] == "now" and not mine and not (len(lead) > 6 and lead[6]):
                bad.append(f"lane {ln['h']}: in committee without a referral of {lead[0]} there")
        rows.append(row)
    return rows


def check_stalled_panels(state, loaded):
    """FAIL where a stalled pair's line under the road claims a passage, reset or report its copies' histories don't
    show, or its road shows Floor ✓ without a counting passage of the lead in that house, or Committee ✓ in the other
    house without the lead's report there (stalled_rows(), 2026-12-06; docs/data-traps.md). LOOK: how many."""
    for s, recs in loaded.items():
        rows = stalled_rows(state, s, recs)
        if not rows:
            continue
        bad = [f"{' / '.join(r['nums'][:2])}: {b}" for r in rows for b in r["bad"]]
        say(state, "LOOK", f"{s}: {len(rows)} stalled pairs' panels checked against their histories")
        if bad:
            say(state, "FAIL", f"{s}: {len(bad)} stalled pairs' panels say what their histories don't, e.g. {bad[:3]}")


# A House re-referral line ("Re-ref. Finance, Ways, and Means Committee", "Re-ref. to Calendar & Rules Committee":
# Tennessee's, 2026-12-05, docs/data-traps.md) read as no step: HB 16 of 2025, re-referred to Finance, Ways and Means and
# placed behind the budget there, still showed "now in Calendar and Rules". A re-referral to a subcommittee keeps the bill
# in its committee (as "Assigned to s/c" does), so only a committee's counts.
# (Only the abbreviated "Re-ref." form: other states' "re-referred" lines mean other things, read by their own converters:
# California's to Appropriations "pursuant to Joint Rule 10.5", Illinois's to Assignments, Virginia's "Rereferred from",
# New Hampshire's Senate re-referrals to the same committee.)
REREF = re.compile(r"Re-ref\.\s+(?:to\s+)?(?:the\s+)?(?!.*\b(?:Subcommittee|s/c)\b)(.+?)\.?$")


def check_rereferrals(state, loaded):
    """FAIL: a bill whose history re-refers it to a committee ("Re-ref. ...") that the record never names among its
    committees, or that is shown in another committee while that re-referral is its latest referral."""
    norm = lambda c: re.sub(r"\b(?:and|the|committee|of|on)\b|[^a-z]", "", (c or "").lower().replace("&", " and "))
    for s, recs in loaded.items():
        missed, wrong, lines = [], [], 0
        for r in recs:
            for v in r["vers"]:
                # (The bill's own house's committees where the record names houses ("H · Finance, Ways and Means"): HB 16
                # of 2025, joined to SB 141, which went to the Senate's committee of that name.)
                # (After the bill passed its own house, the other's: SB 1023 of 2023 re-referred in the House.)
                cs = r.get("comms") or []
                houses = lambda h: {norm(c.split("·")[-1]) for c in cs if c.startswith(f"{h} ·") or not all("·" in x for x in cs)}
                named, crossed = houses(v["p"][0]), False
                last = None
                for a in v.get("actions") or []:
                    t = str(a[1] or "").strip()
                    if not crossed and re.match(r"passed\b(?! on)", t, re.I):
                        crossed, named = True, houses("S" if v["p"][0] == "H" else "H")
                    m = REREF.match(t)
                    if m:
                        lines += 1
                        last = norm(m.group(1))
                        if last and last not in named:
                            missed.append(f"{v['p']} ({m.group(1)})")
                    elif re.match(r"(?:REFERRED TO|Ref\.? to|Refer(?:red)? to|Assigned to s/c|Recalled)\b", t, re.I):
                        last = None
                if last and v.get("committee") and norm(v["committee"]) != last:
                    wrong.append(f"{v['p']} (shown in {v['committee']})")
        if lines:
            say(state, "LOOK", f"{s}: {lines} re-referral lines")
        if missed:
            say(state, "FAIL", f"{s}: {len(missed)} re-referrals to a committee the record doesn't name (read as no step?), "
                               f"e.g. {missed[:4]}")
        if wrong:
            say(state, "FAIL", f"{s}: {len(wrong)} bills shown in another committee after a re-referral, e.g. {wrong[:4]}")


def check_al_votes(state, loaded):
    """Alabama's roll calls left without their members (2026-12-21: alaleg.gov's REST API gives a roll call's number on
    its line but no tally or members; openstates_source.official_votes() puts Open States' copy of each on it;
    docs/data-traps.md, "A roll call's number without its votes"). FAIL: a year with over 5% of its roll calls on bill
    lines and BIRs without members (a join gone wrong, Open States behind, or no copy of the year); LOOK: how many have
    them and how many wait, for a year whose members come from Open States or that has any waiting."""
    if state != "al":
        return
    import json as J
    for s in loaded:
        folder = os.path.join(HERE, "data", "al", str(s))
        try:
            votes = J.load(open(os.path.join(folder, "votes.json"), encoding="utf-8")) or {}
        except (OSError, ValueError):
            continue
        joined = any(isinstance(v, dict) and v.get("from") == "openstates" for v in votes.values())
        keys = set()
        for name, field in (("history.json", "lines"), ("birs.json", "birs")):
            try:
                rows = J.load(open(os.path.join(folder, name), encoding="utf-8")).get(field) or []
            except (OSError, ValueError):
                rows = []
            keys |= {f"{(x.get('body') or '')[:1]}{x['rollCallNbr']}" for x in rows if x.get("rollCallNbr")}
        left = sorted(k for k in keys if k not in votes)
        if not joined and not left:
            continue  # (the Legislature's own copy, every roll call read)
        msg = (f"{s}: {len(keys) - len(left)} of {len(keys)} roll calls have their members"
               + (" (from Open States)" if joined else "")
               + (f"; {len(left)} wait, e.g. {left[:6]}" if left else ""))
        say(state, "FAIL" if keys and len(left) > 0.05 * len(keys) else "LOOK", msg)


def check_openstates(state, C, loaded):
    """The LegiScan states that add Open States' lines (states/openstates_actions.py, 2026-12-14; docs/data-traps.md,
    "A LegiScan copy behind"). LOOK: how many bills Open States had lines of more than OS_LAG days newer than LegiScan's
    copy (the merge adds them), and the newest session shown with no Open States copy. FAIL: a bill Open States' lines say became
    law (signed, without signature, over the veto) that isn't a law here after the merge: Rhode Island's H 7183 / S 2260 of
    2026, made law over the veto on 2026-12-01 and still shown as vetoed."""
    R = getattr(C, "RULES", None)
    if not getattr(R, "openstates", False):
        return
    OSA = importlib.import_module("states.openstates_actions")
    OS_LAG = 7
    for s, recs in loaded.items():
        lines = OSA.lines_for(state, s)
        if not lines:
            if s == max(loaded):
                say(state, "LOOK", f"{s}: no Open States copy (data/{state}/openstates/{s}.json.gz): no lines added")
            continue
        late = [(n, a, b) for n, a, b in OSA.AHEAD.get((state, s), []) if not a or
                (date.fromisoformat(b) - date.fromisoformat(a)).days > OS_LAG]
        got = (R.checks.get(s) or {})
        # Still behind after the merge, of those: Open States' newest line against the record's newest step (which counts
        # the days a state's decode() gives outcomes from its other sources: Maine's signings from laws.py). (Only bills
        # behind in LegiScan's copy: a record dates some lines by the day they name, Oklahoma's "Approved by Governor
        # 05/20/2026" entered on 05-29.)
        today = date.today().isoformat()
        behind = {n for n, _, _ in late}
        still = []
        for r in recs:
            if not any(re.sub(r"^[HS](LD\d)", r"\1", n) in behind for n in r["nums"]):
                continue
            mine = (r.get("last") or "")[:10]
            theirs = max((x[0] for n in r["nums"] for x in lines.get(re.sub(r"^[HS](LD\d)", r"\1", n)) or [] if x[0] and x[0] <= today),
                         default="")
            if theirs and mine and (date.fromisoformat(theirs) - date.fromisoformat(mine)).days > OS_LAG:
                still.append(f"{r['nums'][0]} {mine} -> {theirs}")
        say(state, "LOOK", f"{s}: Open States added {got.get('Open States lines added', 0)} lines to "
                           f"{got.get('bills with Open States lines', 0)} bills; {len(late)} bills were over {OS_LAG} days "
                           f"behind in LegiScan's copy" + (f" (e.g. {[f'{n} {a or None} -> {b}' for n, a, b in late[:3]]})" if late else "")
            + f"; {len(still)} still are on the page" + (f", e.g. {still[:4]}" if still else ""))
        wrong = []
        for r in recs:
            if r["stage"] == 5 or r.get("_kind") == "amendment" or "const" in (r.get("topics") or []):
                continue
            for n in r["nums"]:
                law = OSA.law_line(lines.get(re.sub(r"^[HS](LD\d)", r"\1", n)) or [])
                if law:
                    wrong.append(f"{n} (stage {r['stage']}; Open States {law[0]}: {law[1][:60]})")
                    break
        if wrong:
            say(state, "FAIL", f"{s}: {len(wrong)} bills Open States shows as law aren't laws here, e.g. {wrong[:4]}")


def check_law_list(state, C, loaded):
    """A state whose converter reads the legislature's own list of laws (`law_list()`: Rhode Island's Law Revision Office
    lists, states/ri/laws.py, 2026-12-18) against the laws worked out here, bill by bill. LOOK: the counts (the list's
    chapters and local acts; the laws here, records plus pairs both law, which should be the same) and the rows held back
    until their chapter's page is read (a row whose bill is listed twice, has no date, or never reached the governor in
    LegiScan's copy: the lists have typing slips). FAIL: a bill the list says is law that isn't one here (a veto
    overridden that the history lacks: H 7183 / S 2260 of 2026 before Open States' lines), a law here with a public-law
    chapter in the list but no chapter on its record, and, for a finished year, a law here the list doesn't have (this
    year's list can trail the signing by days: LOOK)."""
    fn = getattr(C, "law_list", None)
    if not fn:
        return
    this_year = date.today().year
    for s, recs in loaded.items():
        got = fn(s, recs)
        if got is None:
            say(state, "LOOK", f"{s}: no list of laws read")
            continue
        rows, use, held = got["rows"], got["use"], got["held"]
        status = {v["p"]: v["statusDesc"] for r in recs if not r.get("xs") for v in r["vers"]}
        laws_here = {n for n, d in status.items() if d == "Became law"}
        pub = sum(1 for e in rows if e["kind"] == "public")
        recs_law = [r for r in recs if r["stage"] == 5 and not r.get("xs")]
        twin = sum(r.get("twinLaws") or 0 for r in recs if not r.get("xs"))
        say(state, "LOOK", f"{s}: the list has {pub} chapters + {len(rows) - pub} local acts = {len(rows)}; here {len(recs_law)} "
                           f"laws + {twin} pairs both law = {len(recs_law) + twin} ({len(laws_here)} bills); "
                           f"{len(set(use) & laws_here)} bills both; {len(held)} rows held back"
            + (f", e.g. {[(e['num'], e['listed'], e['date']) for e in held[:4]]}" if held else ""))
        notlaw = sorted(n for n in use if n not in laws_here)
        if notlaw:
            say(state, "FAIL", f"{s}: {len(notlaw)} bills the list of laws has aren't laws here, e.g. "
                               f"{[(n, status.get(n), use[n][0]['num']) for n in notlaw[:4]]}")
        unlisted = sorted(laws_here - set(use) - {e["bill"] for e in held})
        if unlisted:
            say(state, "FAIL" if s < this_year else "LOOK",
                f"{s}: {len(unlisted)} laws here aren't in the list of laws, e.g. {unlisted[:6]}")
        bare = [r["nums"][0] for r in recs_law if not r.get("chapter") and
                any(e["kind"] == "public" for n in r["nums"] for e in use.get(n) or [])]
        if bare:
            say(state, "FAIL", f"{s}: {len(bare)} laws with a chapter in the list but none on the record, e.g. {bare[:4]}")


def check_light(state):
    """The state's light history (data/<st>/light_<session>.json.gz, states/LIGHT.md): its counts to compare with the
    official totals (LOOK), and what can't be right (FAIL): a date in the future, a law number on a bill that isn't a law,
    passage flags that disagree with the stage, a law with no signature, chapter or other date where the session's laws
    otherwise have one."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import states.light as LH
    P = importlib.import_module(f"states.{state}.profile")
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    for s in LH.sessions_on_disk(P.DATA):
        b = LH.read(P.DATA, s)
        if not b:
            say(state, "FAIL", f"light {s}: unreadable")
            continue
        bills = b["bills"]
        tests = [x["nums"][0] for x in bills if TEST_TITLE.fullmatch(x.get("title") or "")]
        if tests:  # (build_data.py's load_light() leaves them out: Oklahoma's "Test HB9000" to HB9009 of 2019)
            say(state, "LOOK", f"light {s}: {len(tests)} test entries in the file, left out by the build, e.g. {tests[:4]}")
        say(state, "LOOK", f"light {s}: {b['counts']} (compare with the official totals); lacks {b['lacks'] or 'nothing'}; "
                            f"{b.get('noTopic', 0)} with no topic"
                            + (f"; {sum(1 for r in bills if r.get('what'))} with \"What it does\" ({sum(1 for r in bills if r.get('what') and r.get('summary'))} beside a summary)" if "what" in (b.get("has") or []) else ""))
        # (Identical House and Senate bills as one record, as the build pairs them: states/va/convert.py's light_twins().)
        C = importlib.import_module(f"states.{state}.convert") if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "states", state, "convert.py")) else None
        if C is not None and hasattr(C, "light_twins"):
            paired = C.light_twins(s, [dict(x, keyDates=(list(x.get("keyDates") or []) + [""] * 7)[:7], topics=x.get("topics") or [],
                                            vers=x.get("vers") or [], nums=x["nums"]) for x in bills])
            twin = sum(x.get("twinLaws") or 0 for x in paired)
            say(state, "LOOK", f"light {s}: as one record per pair of identical House and Senate bills, {len(paired)} bills, "
                                f"{sum(1 for x in paired if x.get('stage') == 5)} laws + {twin} passed twice = "
                                f"{sum(1 for x in paired if x.get('stage') == 5) + twin} chapters"
                                f" (highest chapter number {max([int(m.group()) if (m := re.match(r'\d+', str(x.get('chapter') or 0))) else 0 for x in bills])})")
        # (Pairs the file holds already: written by a converter that pairs, or by states/light.py --twins, 2026-12-01.)
        if any("twinLaws" in x for x in bills):
            check_twins(state, {f"light {s}": bills})
        check_stalled_pairs(state, {f"light {s}": bills})
        # (A law with a veto and no signature: right only if both houses overrode it. Ohio's HB 258 of 2017, the 2018 heartbeat
        # bill, overridden by the House alone, was shown as law, 2026-12-15: states/oh/convert.py now asks both houses.)
        vetoed_laws = [x["nums"][0] for x in bills if x.get("stage") == 5 and (x.get("keyDates") or [""] * 7)[6:7] != [""]
                       and len(x.get("keyDates") or []) > 6 and not x["keyDates"][5]
                       and x["nums"][0] not in OVERRIDES_CHECKED.get((state, s), ())]
        if vetoed_laws:
            say(state, "LOOK", f"light {s}: {len(vetoed_laws)} laws with a veto and no signature (both houses overrode? check one), e.g. {vetoed_laws[:6]}")
        if C is not None and hasattr(C, "light_twins"):
            check_stalled_pairs(state, {f"light {s} (paired by the build)": paired})
        # (What build_data.py's light_plausible() leaves off the site, said here so a held-back session is seen:
        # Open States' Virginia 2018 and Michigan 2019-20 stop short of the governor's actions, 2026-11-25.)
        laws = sum(1 for x in bills if x.get("stage") == 5)
        waiting = sum(1 for x in bills if x.get("stage") in (3, 4) and "const" not in (x.get("topics") or []))
        one = sum(1 for x in bills if (x.get("stage") or 0) < 3 and (x.get("passedS") or x.get("passedA")))
        if laws > 50 and waiting > 0.15 * (laws + waiting):
            say(state, "LOOK", f"light {s}: left off the site: {waiting} bills past both houses with no outcome against {laws} laws "
                                f"(records that stop short of the governor's actions)")
        elif state not in ("ne", "dc") and len(bills) > 300 and laws > 50 and not one:
            say(state, "LOOK", f"light {s}: left off the site: {laws} laws but no bill past one house only")
        future = sorted({x["nums"][0] for x in bills if any(str(d)[:10] > tomorrow for d in
                         [x.get("first") or "", x.get("last") or ""] + [p for d in x.get("keyDates") or [] for p in str(d).split(";")])})
        if future:
            say(state, "FAIL", f"light {s}: {len(future)} bills dated in the future, e.g. {future[:4]}")
        # (DC's B21-0455 of 2015 had "2016/11/29" from the law library, and the build stopped on it: dates are ISO only.)
        odd = sorted({x["nums"][0] for x in bills if any(p and not re.fullmatch(r"\d{4}-\d\d-\d\d.*", p) for p in
                      [x.get("first") or "", x.get("last") or ""] + [p for d in x.get("keyDates") or [] for p in str(d).split(";")])})
        if odd:
            say(state, "FAIL", f"light {s}: {len(odd)} bills with dates not written YYYY-MM-DD, e.g. {odd[:4]}")
        # A veto overridden later (states/overrides.py, 2026-12-03): a light record keeps no history (and a vetoed
        # record's keyDates[5] isn't a law's date everywhere: North Carolina's is one house's override, H 966 of 2019;
        # Georgia's and South Dakota's the veto's day), so a file from LegiScan's datasets or Open States' files (whose
        # status and classifications missed overrides: Kansas's SB 117 and Hawaii's SB 2077 of 2015-16) whose vetoes
        # were never checked against the source's histories (states/light.py --overrides, which notes each session it
        # checked in states/<st>/light_overrides.json) is listed.
        vetoes = sum(1 for x in bills if x.get("stage") == 6)
        if vetoes and re.search(r"legiscan|open states", b.get("source") or "", re.I) and str(s) not in LH.checked_overrides(state):
            say(state, "LOOK", f"light {s}: {vetoes} vetoes from {'LegiScan' if 'egiScan' in b['source'] else 'Open States'} "
                               f"not yet checked against the source's histories for overrides "
                               f"(python3 states/light.py --overrides {state} {s}; light-history.yml where the zips are kept)")
        chap = [x["nums"][0] for x in bills if x.get("chapter") and x.get("stage") != 5]
        if chap:
            say(state, "FAIL" if len(chap) > 0.005 * len(bills) else "LOOK",
                f"light {s}: {len(chap)} law numbers on bills that aren't laws, e.g. {chap[:4]}")
        # Bills that became law inside a larger bill (states/light.py's mark_part_of(), 2026-12-01): how many, and each must
        # name a law of the file and be a bill that didn't reach the governor itself.
        part = [x for x in bills if x.get("partOf")]
        if part:
            lawnums = {n for x in bills if x.get("stage") == 5 for n in x["nums"]}
            say(state, "LOOK", f"light {s}: {len(part)} bills became law inside a larger bill, in "
                                f"{len({x['partOf'][0] for x in part})} laws")
            badp = [x["nums"][0] for x in part if x["partOf"][0] not in lawnums or (x.get("stage") or 0) >= 4]
            if badp:
                say(state, "FAIL", f"light {s}: {len(badp)} bills marked as law inside a larger bill that isn't a law of "
                                   f"the session, or that reached the governor themselves, e.g. {badp[:4]}")
        one_house = getattr(P, "UNICAMERAL", False) or state == "ne"
        both = [x["nums"][0] for x in bills if not one_house and x.get("stage") in (3, 4, 5, 6)
                and "const" not in (x.get("topics") or []) and not (x.get("passedS") and x.get("passedA"))]
        if both:
            say(state, "FAIL" if len(both) > 0.005 * len(bills) else "LOOK",
                f"light {s}: {len(both)} bills past both houses without both passage flags, e.g. {both[:4]}")
        laws = [x for x in bills if x.get("stage") == 5]
        bare = [x["nums"][0] for x in laws if not x.get("chapter") and not (x.get("keyDates") or [""] * 7)[5]]
        if laws and "chapter" in b["has"] and bare:
            say(state, "FAIL" if len(bare) > 0.02 * len(laws) else "LOOK",
                f"light {s}: {len(bare)} of {len(laws)} laws with neither a chapter nor a signing date, e.g. {bare[:4]}")


def lost_why(r, h, recs):
    """Why a house that passed a bill can have only lost floor votes on record, or "" (2026-12-10, every case read; Arizona's
    reconsiderations read as passages, Oklahoma's missing votes and New Hampshire's SB 46 of 2023 were the errors): the
    vote was on a veto, on the other house's changes or a conference report, on cutting off debate, or on a motion
    against the bill; or it lost and the bill passed another day without a roll call, in a state where that happens (not
    where nearly every passage has its roll call)."""
    k = 1 if h == "S" else 2
    days = {d for d in (r["keyDates"][k] or "").split(";") if d}
    veto = r["keyDates"][6] or ""
    lines = [(str(d)[:10], a) for x in r["vers"] for d, a in x["actions"]]
    why = re.compile(r"reconsider|concur|conference (?:committee )?report|indefinite(?:ly)? postpone|inexpedient|not to pass|"
                     r"accept the (?:majority|minority)|\breport [ab]\b|veto|overrid|recede|insist|recommit|substitute", re.I)
    for v in r["votes"]:
        if v[0] != h or v[1] != "F":
            continue
        d = str(v[3])[:10]
        if (veto and d >= veto) or re.search(r"cloture|override|veto|concur|conference", v[2] or "", re.I) \
                or any(x == d and why.search(a) for x, a in lines) or (days and d not in days and not recorded(recs, h, k)):
            continue
        return ""
    return "explained"


_RECORDED = {}


def recorded(recs, h, k):
    """Whether nearly every passage in this house has its roll call that day."""
    key = (id(recs), h)
    if key not in _RECORDED:
        n = got = 0
        for r in recs:
            fl = {str(v[3])[:10] for v in r["votes"] if v[0] == h and v[1] == "F"}
            for d in (r["keyDates"][k] or "").split(";"):
                if d:
                    n += 1
                    got += d in fl
        _RECORDED[key] = n >= 50 and got >= 0.9 * n
    return _RECORDED[key]


def check_desk(state):
    """Congress: bills still "on the President's desk" well past his 10 days (Sundays not counted), as of the last
    download (2027-01-02: 72 signed on December 30, announced under a title with only a count, whitehouse.py's
    batch_of()). A signature can take a few days to reach Congress's record: LOOK, and FAIL at 5 bills over 3 days late."""
    if state != "us":
        return
    from states.us import convert as C
    from states.us import profile as P
    congress = max(C.CONGRESSES)
    for c in (congress - 1, congress):
        kept = os.path.join(C.folder(c), "whitehouse.json")
        if not os.path.exists(kept):
            continue
        # (A statement that looks like a signing or veto and couldn't be read: whitehouse.py keeps it until it can. FAIL for
        # a week, so it's seen and the reader taught, then LOOK: it may be about something else.)
        for url, u in (json.load(open(kept)).get("_read", {}).get("unread") or {}).items():
            say(state, "FAIL" if u["day"] >= (date.today() - timedelta(7)).isoformat() else "LOOK",
                f"{c}th Congress: a White House statement that may be a signing or veto wasn't read: {u['title']!r} ({u['day']}) {url}")
        asof = date.fromtimestamp(os.path.getmtime(kept))
        late = []
        for r in C.load_session(P.session_of_congress(c))[0]:
            sent = [str(d)[:10] for x in r["vers"] for d, a in x["actions"] if a.startswith("Presented to the President")]
            if r["stage"] != 4 or not sent:
                continue
            d, n = date.fromisoformat(min(sent)), 0
            while n < 10:
                d += timedelta(1)
                n += d.weekday() != 6
            if d < asof:
                late.append(((asof - d).days, r["nums"][0]))
        old = [x for x in late if x[0] > 3]
        signed = [r["nums"][0] for r in C.load_session(P.session_of_congress(c))[0] if r["stage"] == 4
                  and any(re.match(r"SIGNED BY THE PRESIDENT", a) for x in r["vers"] for _, a in x["actions"])]
        if signed:
            say(state, "FAIL", f"{c}th Congress: {len(signed)} bills the President signed still shown on the desk: {signed[:12]}")
        if late:
            say(state, "FAIL" if len(old) >= 5 else "LOOK", f"{c}th Congress: {len(late)} bills on the President's desk past the "
                f"10 days, no outcome known ({len(old)} by more than 3 days): {[n for _, n in sorted(late, reverse=True)][:12]}")


def side_by_side(states, jobs):
    """Each state's check in its own process, `jobs` at a time; printed in the order given. A check that stops without
    its closing count (an error, or out of memory) is a FAIL of that state, and the others still run."""
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    one = lambda s: subprocess.run([sys.executable, os.path.abspath(__file__), s], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, errors="replace")
    with ThreadPoolExecutor(jobs) as pool:
        for state, run in zip(states, pool.map(one, states)):
            body, mark, tail = run.stdout.rpartition("\n\n")
            m = re.match(r"(\d+) problem\(s\)((?:\n- .*)*)\s*$", tail)
            found = m.group(2).split("\n- ")[1:] if m else []
            if m and len(found) == int(m.group(1)) and run.returncode == (1 if found else 0):
                print(body, flush=True)
                fails.extend(found)
            else:
                print(run.stdout, flush=True)
                say(state, "FAIL", f"the check itself stopped before its end (exit {run.returncode})")


def main():
    args, jobs = sys.argv[1:], 1
    if args[:1] == ["--jobs"]:
        jobs, args = int(args[1]), args[2:]
    states = args or STATES
    if jobs > 1:
        side_by_side(states, jobs)
        states = []
    for state in states:
        check(state)
        check_vacant(state)
        check_balance(state)
        check_light(state)
        check_rules(state)
        check_desk(state)
    print(f"\n{len(fails)} problem(s)" + ("".join(f"\n- {f}" for f in fails) if fails else ""))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

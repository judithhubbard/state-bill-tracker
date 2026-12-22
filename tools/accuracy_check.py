#!/usr/bin/env python3
"""The daily accuracy check (approved by the owner, 2026-12-01; built 2026-12-02 for the January 2027 sessions): what the
LIVE site says about a sample of bills against what each legislature's own source says now. When fifty legislatures
move at once, the worst failure is a wrong or stale status on a bill someone follows that nobody notices; check_site.py's
freshness() sees a download stop, openstates_check.py a state falling behind Open States', and this one the bills
themselves.

Our side: exactly what a visitor's pages read. /status.json names each state's live sessions (the current one and next
year's prefiled bills) and their status pieces; the sample is drawn from the whole status file
(/<st>/data/status_<session>.json), then each sampled bill is read from its piece (data/v/<session>.<hash>.t<k>.json,
the piece build_data.py's shard_of() puts it in): its stage, last action's day and words.

The sample, per state and session each day (SAMPLE bills, PREFILED for next year's prefiled bills), rotating by date:
  1. the bills most starred on the site (stars minus unstars, GoatCounter's events over the last 30 days, read by
     tools/goatcounter.py; GOATCOUNTER_TOKEN);
  2. bills the official source says changed in the last week (a reader's recent(), when it has a cheap list), else
     bills our own record shows moving in the last week;
  3. random bills of the session.
A reader with bulk() (the LegiScan states: the master list the download saved, no queries) compares every bill.

Their side: tools/accuracy/<st>.py's official() (tools/accuracy/__init__.py says what it returns), each reading one bill
the way that state's download does, from the same server, at the state's own pace (or slower), so the check never costs
a legislature more than a normal run: about SAMPLE requests or a few times that a day. States run in parallel; each has
STATE_BUDGET seconds.

Each bill is then one of:
  ok         the same newest step (within a day) and no conflicting stage;
  stale      their newest real step (not paperwork: PAPERWORK, the reader's ROUTINE) is STALE_DAYS or more after ours;
  different  ours is current (their newest step no more than a day after ours) but the stage disagrees: the reader's
             stage when it gives one (0/1 are one class, 3/4 a LOOK only), else the decisive outcome its lines show (a
             law, a veto, sent to the governor) against ours;
  missing    the source has a bill (starred, or in its recent list) our site doesn't;
  notfound   our bill, which the source doesn't answer for (a numbering slip in the reader, or a withdrawn record);
  error      the source didn't answer (counted, never a failure by itself: freshness() reports dead downloads).
A state FAILS (the run fails, GitHub emails the owner) with any "different", any "missing" starred bill, or more than
STALE_FAIL stale bills; fewer stale, notfound and a third or more errors are LOOKs. KNOWN lists differences read and
explained, which aren't counted. Off-session states have nothing moving, so nothing can be stale.

Usage: python3 tools/accuracy_check.py [--states "wa ny"] [--sample N] [--site URL] [--verbose]
          [--simulate st:NUM:stage:YYYY-MM-DD]   (pretend our row says that, to see the check fail)
Writes the table and the mismatches to $GITHUB_STEP_SUMMARY when set; exits 1 on a FAIL."""
import importlib, json, os, random, re, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import accuracy as A  # noqa: E402
import goatcounter as G  # noqa: E402

SITE = os.environ.get("ACCURACY_SITE", "https://statebilltracker.org/")
DATA = os.environ.get("CHECK_DATA") or os.path.join(HERE, "data")
SAMPLE, PREFILED = 8, 2
STALE_DAYS = 2      # their newest real step this many days or more after ours is stale (the publish delay is hours)
STALE_FAIL = 2      # more stale bills than this in a state fail the run
STATE_BUDGET = 240  # seconds a state's reads may take
WORKERS = 16
# Readers shared by several states: state -> module in tools/accuracy/.
READERS = {"tn": "legiscan", "ok": "legiscan", "me": "legiscan", "ri": "legiscan"}
# Differences read and explained (state -> {number: why}); not counted.
KNOWN = {
    "ri": {"H8058": "LegiScan codes it enrolled (its history puts a Senate line, \"House passed in concurrence\", on the "
                    "House bill); it went to Senate Judiciary on 2026-06-09 and stopped there: ours is right",
           "S2260": "LegiScan still ends at \"Vetoed by Governor\" (2026-06-24); both houses overrode the veto in December "
                    "(the Senate 2026-12-01; Open States' history lines, states/openstates_actions.py): ours is right",
           "H7183": "S2260's House twin: the veto overridden in December, which LegiScan doesn't have yet: ours is right"},
}
# States not checked, and why (shown in the summary).
SKIP = {
    "az": "Arizona's permission (apps.azleg.gov) covers downloading changed bills at one request every 10 seconds, "
          "and azleg.gov's 120-second crawl delay is spent on agendas; Open States' check covers it",
}


def fetch(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": A.AGENT + " accuracy check"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3)


def shard_of(num, n):
    """build_data.py's shard_of(): FNV-1a of the number without its version letter."""
    h = 0x811C9DC5
    for c in re.sub(r"(?<=\d)[A-Z]$", "", num).encode():
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h % n


class Ours:
    """A state's session as the live site has it."""

    def __init__(self, st, session, facts):
        self.st, self.session, self.facts = st, session, facts
        self.whole = fetch(f"{SITE}{st}/data/status_{session}.json")
        self.bills = self.whole.get("bills") or {}
        self.alias = self.whole.get("alias") or {}
        h = facts.get("h") or ""
        self.hashes = [h[i:i + 8] for i in range(0, len(h), 8)]
        self.pieces = {}

    def lead(self, num):
        num = re.sub(r"(?<=\d)[A-Z]$", "", num)
        return num if num in self.bills else self.alias.get(num)

    def row(self, num):
        """The bill's row from its status piece (what a visitor's page reads), else the whole file's."""
        lead = self.lead(num)
        if not lead:
            return None
        if self.hashes:
            k = shard_of(lead, len(self.hashes))
            if k not in self.pieces:
                try:
                    self.pieces[k] = fetch(f"{SITE}{self.st}/data/v/{self.session}.{self.hashes[k]}.t{k}.json")
                except Exception:
                    self.pieces[k] = None
            piece = self.pieces[k]
            if piece and lead in (piece.get("bills") or {}):
                return piece["bills"][lead]
        return self.bills.get(lead)


def starred(days=30):
    """{st: [number, ...]} bills with more stars than unstars, most first (tools/goatcounter.py; needs
    GOATCOUNTER_TOKEN or ~/.goatcounter_token, else {})."""
    if not G.token():
        return {}
    try:
        out = G.most_starred(days)
    except Exception as e:
        print(f"  (GoatCounter: {e}; no starred bills this time)")
        return {}
    print(f"  GoatCounter: {sum(map(len, out.values()))} starred bills in {len(out)} states (last {days} days)")
    return out


def reader(st):
    name = READERS.get(st, st)
    if not os.path.exists(os.path.join(HERE, "tools", "accuracy", f"{name}.py")):
        return None
    argv = sys.argv
    sys.argv = [argv[0]]  # (some fetch modules read sys.argv when imported)
    try:
        return importlib.import_module(f"accuracy.{name}")
    finally:
        sys.argv = argv


def compare(ours_row, theirs, routine=None):
    """(kind, detail) for one bill."""
    o_stage, o_last, o_words = ours_row[2], ours_row[3] or "", ours_row[4] if len(ours_row) > 4 else ""
    lines = theirs.get("lines") or []
    t_last, t_words = theirs.get("last") or "", theirs.get("words") or ""
    if lines:
        d, w = A.newest(lines, routine)
        if d and d >= t_last:
            t_last, t_words = d, w
    t_stage = theirs.get("stage")
    t_level = A.stage_level(t_stage) if t_stage is not None else A.level(lines) if lines else None
    if len(ours_row) > 6 and ours_row[6] == "const":
        # (A constitutional amendment stops at stage 3 on our site: it goes to the voters, not the governor; some
        # sources log the governor receiving it or call it "passed".)
        t_stage = min(t_stage, 3) if t_stage is not None else None
        t_level = None
    elif o_stage == 3 and re.search(r"\b(?:referred to the (?:voters|people)|to the voters|ballot)\b", o_words or "", re.I):
        # (A bill the legislature sent to the voters (Colorado's referred measures) isn't a law on our site either,
        # whatever the source's status says: 2026-12-14, Colorado SB26-135, "Referred to the voters", theirs stage 5.)
        t_stage = min(t_stage, 3) if t_stage is not None else None
        t_level = None
    # (A step they took today or yesterday can't be in our copy yet: the download, the publish and this check are hours
    # apart. 2026-12-22: four D.C. bills sent to the Mayor that day failed as stale, read hours before the Council's
    # record changed. Behind, not stale; tomorrow's check sees them.)
    if t_last and t_last >= (date.today() - timedelta(days=1)).isoformat() and t_last > o_last:
        return "behind", f"their newest step is from {t_last}, too recent for our copy: “{t_words[:90]}”"
    if t_last and o_last and A.days_between(o_last, t_last) >= STALE_DAYS:
        return "stale", f"theirs {t_last} “{t_words[:90]}”; ours {o_last} “{o_words[:90]}” (stage {o_stage})"
    if t_last and not o_last:
        return "stale", f"theirs {t_last} “{t_words[:90]}”; ours has no action"
    if t_stage is not None:
        cls = lambda s: {0: 0, 1: 0, 3: 3, 4: 3}.get(s, s)
        if cls(t_stage) != cls(o_stage):
            return "different", f"stage: theirs {t_stage}, ours {o_stage} (theirs {t_last} “{t_words[:90]}”; ours {o_last} “{o_words[:90]}”)"
        if t_stage != o_stage and {t_stage, o_stage} == {3, 4}:
            return "minor", f"stage: theirs {t_stage}, ours {o_stage}"
    elif t_level:
        o_level = A.stage_level(o_stage)
        bad = (t_level == "law" and o_stage != 5) or (t_level == "veto" and o_stage not in (6, 5)) or \
              (t_level == "gov" and o_stage < 3) or (o_level in ("law", "veto") and t_level == "gov") or \
              (t_level == "veto" and o_stage == 5 and not theirs.get("law"))
        if bad:
            return "different", f"outcome: theirs {t_level} (“{t_words[:90]}” {t_last}); ours stage {o_stage} “{o_words[:90]}”"
    if t_last and o_last and t_last > o_last:
        return "behind", f"a day: theirs {t_last}, ours {o_last}"
    return "ok", f"ours stage {o_stage} on {o_last}; theirs {t_stage if t_stage is not None else t_level or '-'} on {t_last or '-'}"


def judge(st, num, row, theirs, routine):
    """compare(), with KNOWN's explained differences set apart."""
    kind, detail = compare(row, theirs, routine)
    if num in KNOWN.get(st, {}) and kind in ("stale", "different", "minor"):
        return "known", KNOWN[st][num]
    return kind, detail


def pick(st, session, ours, mod, ctx, stars, n, rng):
    """The day's sample: [(number, why)]."""
    out, seen = [], set()

    def add(num, why):
        lead = ours.lead(num) or re.sub(r"(?<=\d)[A-Z]$", "", num)
        if lead not in seen and len(out) < n:
            seen.add(lead)
            out.append((lead, why))

    for num in (stars.get(st) or [])[: max(1, n // 4)]:
        add(num, "starred")
    week = (date.today() - timedelta(days=7)).isoformat()
    moved = []
    if hasattr(mod, "recent"):
        try:
            moved = list(mod.recent(session, ctx, week) or [])
        except Exception as e:
            ctx.notes.append(f"recent(): {type(e).__name__}: {str(e)[:80]}")
    why = "moved (theirs)" if moved else "moved (ours)"
    if not moved:
        moved = [k for k, r in ours.bills.items() if (r[3] or "") >= week]
    rng.shuffle(moved)
    for num in moved[: max(1, (n * 3) // 8)]:
        add(num, why)
    # Random ones: two in three still undecided (where a stale status hurts most), the rest any bill (a law or a veto
    # shown wrongly hurts too).
    live = [k for k, r in ours.bills.items() if r[2] < 5]
    rest = list(ours.bills)
    rng.shuffle(live)
    rng.shuffle(rest)
    left = n - len(out)
    for num in live[: (left * 2 + 2) // 3]:
        add(num, "random")
    for num in rest:
        if len(out) >= n:
            break
        add(num, "random")
    return out


def check_state(st, sessions, stars, args):
    """[(session, results, ctx)] for one state."""
    mod = reader(st)
    if not mod:
        return st, None, "no reader"
    ctx = A.Ctx(st, getattr(mod, "PACE", 2.0), STATE_BUDGET, os.path.join(DATA, st))
    routine = getattr(mod, "ROUTINE", None)
    rng = random.Random(f"{date.today().isoformat()}:{st}")
    out = []
    for session, facts in sessions:
        try:
            ours = Ours(st, session, facts)
        except Exception as e:
            out.append((session, [("?", "", "error", f"our status file: {e}", None, None)]))
            continue
        res = []
        sim = [s for s in args["simulate"] if s[0] == st]
        if hasattr(mod, "bulk"):
            try:
                theirs_all = mod.bulk(session, ctx) or {}
            except Exception as e:
                theirs_all, _ = {}, ctx.notes.append(f"bulk(): {type(e).__name__}: {str(e)[:100]}")
            # Identical House and Senate bills our record joins (VT's H772 and S309, states/twins.py) are one record,
            # as far along as the further of the two: compare it with that one, not with each (2026-12-02: S309, still
            # in committee, read as "different" from H772, which passed the House).
            pick_of = {}
            for k, t in theirs_all.items():
                lead = ours.lead(k)
                if lead:
                    best = pick_of.get(lead)
                    if best is None or (t.get("stage", 0), t.get("last") or "") > (theirs_all[best].get("stage", 0), theirs_all[best].get("last") or ""):
                        pick_of[lead] = k
            for num, why in [(k, "all") for k in theirs_all]:
                lead = ours.lead(num)
                if not lead or pick_of.get(lead) != num:
                    # (A bulk list holds records the converter leaves out by design: resolutions, papers with no LD;
                    # lost bills are the bill-count checks' to find: check_site.py, openstates_check.py.)
                    continue
                row = ours.bills[lead]
                for s in sim:
                    if s[1] == lead:
                        row = [*row[:2], s[2], s[3], "(simulated)", *row[5:]]
                kind, detail = judge(st, lead, row, theirs_all[num], routine)
                res.append((lead, why, kind, detail, row, theirs_all[num]))
            if theirs_all:
                out.append((session, res))
                continue
        n = args["sample"] if facts.get("p") == "./" else PREFILED
        sample = pick(st, session, ours, mod, ctx, stars, n, rng)
        for s in sim:
            if s[1] not in {x for x, _ in sample}:
                sample.insert(0, (s[1], "simulated"))
        for num, why in sample:
            if ctx.over():
                res.append((num, why, "error", "the state's time ran out", None, None))
                continue
            row = ours.row(num)
            try:
                theirs = mod.official(session, num, ctx)
            except A.Gap as e:
                res.append((num, why, "gap", str(e)[:160], row, None))
                continue
            except Exception as e:
                res.append((num, why, "error", f"{type(e).__name__}: {str(e)[:120]}", row, None))
                continue
            if row is None:
                if theirs:
                    res.append((num, why, "missing", "the source has it; our site doesn't", None, theirs))
                continue
            for s in sim:
                if s[1] == num:
                    row = [*row[:2], s[2], s[3], "(simulated)", *row[5:]]
            if theirs is None:
                res.append((num, why, "notfound", "the official source has no such bill (or the reader's number is wrong)", row, None))
                continue
            kind, detail = judge(st, num, row, theirs, routine)
            res.append((num, why, kind, detail, row, theirs))
        out.append((session, res))
    ctx.elapsed = time.time() - ctx.started
    return st, out, ctx


def main():
    a = sys.argv[1:]
    only = set(a[a.index("--states") + 1].split()) if "--states" in a else None
    args = {"sample": int(a[a.index("--sample") + 1]) if "--sample" in a else SAMPLE, "verbose": "--verbose" in a,
            "simulate": [(s.split(":")[0], s.split(":")[1], int(s.split(":")[2]), s.split(":")[3])
                         for i, s in enumerate(a) if i and a[i - 1] == "--simulate"]}
    global SITE
    if "--site" in a:
        SITE = a[a.index("--site") + 1].rstrip("/") + "/"
    status = fetch(f"{SITE}status.json")
    stars = starred()
    jobs = {}
    for st in sorted(status):
        if only and st not in only:
            continue
        if st in SKIP:
            continue
        sess = [(s, f) for s, f in sorted(status[st].items()) if f.get("l")]
        if sess:
            jobs[st] = sess
    t0 = time.time()
    results = {}
    with ThreadPoolExecutor(WORKERS) as ex:
        for st, out, ctx in ex.map(lambda st: check_state(st, jobs[st], stars, args), list(jobs)):
            results[st] = (out, ctx)
            if out:
                print(f"  {st}: {sum(len(r) for _, r in out)} bills, {ctx.requests} requests, "
                      f"{ctx.elapsed:.0f} s", flush=True)
    lines, rows, fails, looks = [], [], [], []
    no_reader = []
    for st in sorted(results):
        out, ctx = results[st]
        if out is None:
            no_reader.append(st)
            continue
        for session, res in out:
            count = {}
            for r in res:
                count[r[2]] = count.get(r[2], 0) + 1
            label = f"{st} {session}"
            bad = [r for r in res if r[2] in ("stale", "different", "missing", "notfound", "minor")]
            starred_missing = [r for r in res if r[2] == "missing" and r[1] in ("starred", "simulated")]
            fail = count.get("different", 0) > 0 or count.get("stale", 0) > STALE_FAIL or starred_missing
            errs = count.get("error", 0)
            if fail:
                fails.append(label)
            elif bad or (res and errs * 3 >= len(res)):
                looks.append(label)
            rows.append([label, len(res), count.get("ok", 0) + count.get("behind", 0), count.get("stale", 0),
                         count.get("different", 0), count.get("missing", 0), count.get("notfound", 0), errs,
                         count.get("gap", 0), ctx.requests, f"{ctx.elapsed:.0f}",
                         "FAIL" if fail else "LOOK" if bad or (res and errs * 3 >= len(res)) else "ok"])
            if errs and not args["verbose"]:
                first = next(r for r in res if r[2] == "error")
                lines.append(f"{'LOOK' if errs * 3 >= len(res) else 'note'} {label}: {errs} of {len(res)} unreachable "
                             f"(first: {first[0]}: {first[3]})")
            if count.get("gap") and not args["verbose"]:
                first = next(r for r in res if r[2] == "gap")
                lines.append(f"note {label}: {count['gap']} of {len(res)} in a known gap of the source ({first[3]})")
            for num, why, kind, detail, row, theirs in res:
                if kind in ("stale", "different", "missing", "notfound", "minor", "known") or \
                        (kind == "error" and args["verbose"]) or args["verbose"]:
                    url = (theirs or {}).get("url") or ""
                    lines.append(f"{'FAIL' if fail and kind in ('stale', 'different', 'missing') else 'LOOK' if kind != 'ok' else '  ok'} "
                                 f"{label} {num} ({why}): {kind}{': ' + detail if detail else ''}{' ' + url if url else ''}")
        for note in ctx.notes:
            lines.append(f"LOOK {st}: {note}")
    head = ["State, session", "Checked", "Same", "Stale", "Different", "Missing", "Not found", "Unreachable", "Source gap", "Requests", "Seconds", ""]
    table = "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n" + \
            "\n".join("| " + " | ".join(str(x) for x in r) + " |" for r in rows)
    print()
    print(table)
    print()
    for l in lines:
        print(l)
    skipped = [f"{st} ({SKIP[st]})" for st in sorted(SKIP) if not only or st in only] + \
              [f"{st} (no reader yet)" for st in no_reader]
    if skipped:
        print("Not checked: " + "; ".join(skipped))
    total_req = sum(ctx.requests for out, ctx in results.values() if out)
    print(f"accuracy: {sum(r[1] for r in rows)} bills in {len(rows)} sessions, {total_req} requests, {time.time() - t0:.0f} s; "
          f"{len(fails)} failing ({', '.join(fails) or 'none'}), {len(looks)} to look at")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write("### Accuracy check: the live site against each legislature's own record\n\n" + table + "\n\n")
            if lines:
                fh.write("\n".join(f"- {l}" for l in lines[:200]) + "\n\n")
            if skipped:
                fh.write("Not checked: " + "; ".join(skipped) + "\n\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""The statistics, checked against themselves on the live site (2026-12-22, the owner's yes; docs/features.md).

Two checks, every place (build_site.sh's STATES), reading what visitors' browsers read (the page's list and stats parts,
compare.json), no legislature's site:

1. One number, the same everywhere: for the past sessions the Statistics tab counts (insights.pastSessions), the laws in
   "Outcomes by session" (the list part's outcomes), in the Odds chart (insights.odds.all.intro[1]), in the Timing chart
   (insights.months.all.law, its "Next year" columns included) and in /compare/ (compare.json, per session). Timing
   leaving out laws signed more than MONTHS_AFTER months after a session or with no date is the kind of gap this finds
   (New York City's 41 and 49 laws, 2026-12-22).
2. Finished sessions don't change: each session before the current one, its outcomes (bills, passed, laws, vetoed), its
   odds in compare.json, against the last run's snapshot (.stats-audit/<st>.json, an Actions cache, as
   contacts_audit.py's). A converter change that quietly breaks old data shows the next morning. A failing place keeps
   its old snapshot until fixed, accepted (STATS_ACCEPT="ny nj" or "all", publish.yml's -f stats_accept=) or 7 days pass.

FAIL (exit 1) on a difference over max(TOL_N, TOL_SHARE of the number); smaller ones are warnings. KNOWN: explained
differences, by place. Test with STATS_AUDIT_DIR, STATS_AUDIT_DRY=1 (no snapshot written), SITE (another root), and
place codes as arguments.
"""
import gzip, json, os, re, sys, time, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE", "https://statebilltracker.org/").rstrip("/") + "/"
AUDIT = os.environ.get("STATS_AUDIT_DIR", os.path.join(ROOT, ".stats-audit"))
DRY = os.environ.get("STATS_AUDIT_DRY") == "1"
ACCEPT = set((os.environ.get("STATS_ACCEPT") or "").split())
TOL_N, TOL_SHARE = 2, 0.005
KNOWN = {   # {st: {check name: reason}}
    # (Timing places a law by the month it was signed; these laws have no date there, found 2026-12-26.)
    "ne": {"Timing chart": "21 laws of 2019-21 settled from the Clerk's worksheets, which give no dates"},
    "ks": {"Timing chart": "6 laws of 2017-21 whose older records give no signing date"},
    "oh": {"Timing chart": "4 laws of 2017-19 dated more than six months after their session"},
    "sea": {"Timing chart": "5 bills that became law a year or more after their own Council period"},
}


def get(path):
    for i in range(3):
        try:
            req = urllib.request.Request(SITE + path, headers={"User-Agent": "statebilltracker.org stats check"})
            b = urllib.request.urlopen(req, timeout=60).read()
            return json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b) if not path.endswith("/") else b.decode()
        except Exception:
            if i == 2:
                raise
            time.sleep(3)


def places():
    """The places the site builds: build_site.sh's STATES, and New York."""
    sh = open(os.path.join(ROOT, "build_site.sh")).read()
    return sorted(set(re.search(r'STATES=\$\{ONLY:-"([^"]+)"\}', sh).group(1).split()) | {"ny"})


def far(a, b):
    """Over the threshold: the larger of TOL_N and TOL_SHARE of the bigger number."""
    return abs(a - b) > max(TOL_N, TOL_SHARE * max(abs(a), abs(b)))


def read(st):
    html = get(f"{st}/")
    lm = re.search(r'data/v/(\d+)\.([0-9a-f]+)\.list\.json\.gz', html)
    pm = re.search(r'data-parts="([^"]*)"', html)
    if not lm or not pm:
        return None
    session, lh = lm.group(1), lm.group(2)
    parts = dict(p.split(":") for p in pm.group(1).split())
    lst = get(f"{st}/data/v/{session}.{lh}.list.json.gz")
    stats = get(f"{st}/data/v/{session}.{parts['stats']}.stats.json.gz")
    try:
        cmp_ = get(f"{st}/data/compare.json")
    except Exception:
        cmp_ = None
    return {"session": int(session), "list": lst, "insights": stats.get("insights") or {}, "compare": cmp_}


def laws_of(outcomes, s):
    return ((outcomes.get(str(s)) or {}).get("all") or [0, 0, 0, 0])


def agree(st, d):
    """Check 1: the same laws everywhere. [(level, message)]."""
    out, I, oc = [], d["insights"], d["list"].get("outcomes") or {}
    past = I.get("pastSessions") or []
    cycle = bool(I.get("cycleNow") is not None or d["list"].get("cycle"))
    if not past:
        return out
    # (By cycle, a past "session" is the cycle's first year: its two years' outcomes together.)
    yrs = [y for s in past for y in ((s, s + 1) if cycle and str(s + 1) in oc and s + 1 not in past else (s,))]
    oc_laws = sum(laws_of(oc, y)[2] for y in yrs)
    odds = ((I.get("odds") or {}).get("all") or {}).get("intro") or [0, 0]
    # (Timing's laws are "signed", and a law passed over a veto counts there as a veto: added back from the Odds chart's
    # "overridden". Read as "law" until 2026-12-26, a name the build never wrote, so this comparison never ran.)
    months = ((I.get("months") or {}).get("all") or {}).get("signed")
    tm = sum(months) + ((odds_all := (I.get("odds") or {}).get("all") or {}).get("overridden") or [0])[0] if isinstance(months, list) else None
    span = f"{min(yrs)}-{max(yrs)}" if len(yrs) > 1 else str(yrs[0])
    if tm is None:
        out.append(("WARN", f"{span}: no Timing laws to compare (insights.months.all.signed missing)"))
    for name, v in (("Odds chart", odds[1]), ("Timing chart", tm)):
        if v is None:
            continue
        if v != oc_laws:
            lvl = "FAIL" if far(v, oc_laws) and name not in KNOWN.get(st, {}) else "WARN"
            out.append((lvl, f"{span}: laws: Outcomes by session {oc_laws:,}, {name} {v:,}"
                        f"{' (' + KNOWN[st][name] + ')' if name in KNOWN.get(st, {}) else ''}"))
    # /compare/: general bills, one session a row, constitutional amendments left out (and counted, "left"): with them
    # back, the pooled sessions' rows must give the Odds chart's general bills ("all|g").
    g = ((I.get("odds") or {}).get("all|g") or {}).get("intro")
    rows = [r for r in ((d["compare"] or {}).get("sessions") or []) if r.get("session") in past or (cycle and r.get("session", 0) - 1 in past)]
    if g and rows:
        cb = sum(((r.get("odds") or {}).get("intro") or [0, 0])[0] + ((r.get("left") or {}).get("const") or 0) for r in rows)
        cl = sum(((r.get("odds") or {}).get("intro") or [0, 0])[1] for r in rows)
        for name, a, b in (("general bills", g[0], cb), ("general laws", g[1], cl)):
            if a != b:
                lvl = "FAIL" if far(a, b) and "compare" not in KNOWN.get(st, {}) else "WARN"
                out.append((lvl, f"{span}: {name}: Odds chart {a:,}, /compare/ {b:,}"))
    return out


def snapshot(d):
    oc, cur = d["list"].get("outcomes") or {}, d["session"]
    snap = {"outcomes": {s: laws_of(oc, s)[:4] for s in oc if int(s) < cur}}
    snap["compare"] = {str(r["session"]): (r.get("odds") or {}).get("intro") for r in ((d["compare"] or {}).get("sessions") or [])
                       if r.get("session") is not None and r["session"] < cur}
    return snap


def stable(st, snap):
    """Check 2: finished sessions against the last snapshot. ([(level, message)], whether to keep the old snapshot)."""
    p = os.path.join(AUDIT, f"{st}.json")
    try:
        old = json.load(open(p))
    except (OSError, ValueError):
        return [], False
    out, words = [], ("bills", "passed", "laws", "vetoed")
    for s, v in snap["outcomes"].items():
        w = (old.get("outcomes") or {}).get(s)
        if not w:
            continue
        for i, name in enumerate(words):
            if i < len(v) and i < len(w) and v[i] != w[i]:
                out.append(("FAIL" if far(v[i], w[i]) else "WARN", f"{s}: {name} {w[i]:,} → {v[i]:,} since {old.get('day', '?')}"))
    for s, v in snap["compare"].items():
        w = (old.get("compare") or {}).get(s)
        if w and v and v != w and (far(v[0], w[0]) or far(v[1], w[1])):
            out.append(("FAIL", f"{s}: /compare/ bills, laws {w} → {v} since {old.get('day', '?')}"))
    failed = any(l == "FAIL" for l, _ in out)
    keep = failed and st not in ACCEPT and "all" not in ACCEPT and (date.today() - date.fromisoformat(old.get("first_fail") or str(date.today()))).days < 7
    if keep:
        old.setdefault("first_fail", str(date.today()))
        snap.clear()
        snap.update(old)
    return out, keep


def main():
    want = sys.argv[1:] or places()
    os.makedirs(AUDIT, exist_ok=True)
    fails, report = 0, []
    for st in want:
        try:
            d = read(st)
        except Exception as e:
            report.append((st, [("WARN", f"couldn't read the live data ({type(e).__name__}: {e})")]))
            continue
        if not d:
            report.append((st, [("WARN", "no list or stats part named on the page")]))
            continue
        lines = agree(st, d)
        snap = snapshot(d)
        moved, kept = stable(st, snap)
        lines += moved
        if not kept:
            snap.pop("first_fail", None)
            snap["day"] = str(date.today())
        if not DRY:
            json.dump(snap, open(os.path.join(AUDIT, f"{st}.json"), "w"))
        if lines:
            report.append((st, lines))
        fails += sum(l == "FAIL" for l, _ in lines)
        time.sleep(0.5)
    for st, lines in report:
        for l, m in lines:
            print(f"{l} {st}: {m}")
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a") as f:
            f.write("## Statistics check\n\n" + ("\n".join(f"- **{l}** {st}: {m}" for st, ls in report for l, m in ls) or "No problems.") + "\n")
    print(f"Statistics check: {len(want)} places, {fails} failing." if fails else f"Statistics check: {len(want)} places, no problems.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

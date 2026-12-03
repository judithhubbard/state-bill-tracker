"""How many bills on each national issue the light history's years (2015-2022) would miss because a light record keeps
only the title and the summary cut at 600 characters (states/light.py), or the title alone where the state's light files
lack summaries (2026-11-29, the owner's question).

Measured on the full sessions (2023 on), from the published bills test/issues/get.py saves in .issues-cache/, matched by
issues.py three ways:
  A  as the site does: title and summary, plus "What it does" (texts 0, 3, 4, as build_data.py's issue_inputs())
  B  a light record with a summary: title and the summary cut at 600 characters, no "What it does" (for a session
     whose published summaries are empty, as Illinois's, "What it does" cut at 600 stands in: its light records' summary)
  C  a light record with titles only
  D  a light record with a summary and "What it does" beside it (states/light.py's add_what(beside=True), 2026-12-02:
     Kentucky's, Indiana's, Delaware's, Nevada's long titles with their digests): title, summary and "What it does",
     each cut at 600 characters
Recall of B, C and D is |A and B| / |A| and so on. Each state's shares of light records with a summary (one that isn't
its title again), and of those with "What it does" beside it, weigh D, B and C into an estimate for its light years.

    python3 test/issues/get.py               # once (about 10 minutes; skips files already saved)
    python3 test/issues/light_recall.py [CACHE_DIR ...] [--write] [--assume=ca,ga] > report.md
writes a Markdown report on stdout and the per-bill misses to .issues-cache/light_recall.json.
(Congress's records' "sections" and Alaska's "aka" titles aren't in the published data, so A is a little lower there than
on the site.)"""
import collections, glob, gzip, json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
import issues  # noqa: E402
from states.light import restates  # noqa: E402

FIRST_FULL = 2023
ARGS = sys.argv[1:]
# --write: also write issues_recall.json (each issue's estimated recall for the light years, which issues_site.py words
# the issue pages' notes from). --assume=ca,ga: count those states' light records as all having "What it does" (a
# projection, for a hook whose rerun is still to come; never with --write).
WRITE = "--write" in ARGS
ASSUME = next((a.split("=", 1)[1].split(",") for a in ARGS if a.startswith("--assume=")), [])
DIRS = [a for a in ARGS if not a.startswith("--")] or [os.path.join(ROOT, ".issues-cache")]
OUT = os.path.join(ROOT, "issues_recall.json")


def light_share():
    """{state: (light records, share with a summary of their own, share with "What it does" beside a summary)} from
    data/<st>/light_<session>.json.gz."""
    out = {}
    for st_dir in sorted(glob.glob(os.path.join(ROOT, "data", "*"))):
        n = withs = beside = 0
        for p in glob.glob(os.path.join(st_dir, "light_*.json.gz")):
            if not re.search(r"light_\d{4}\.json\.gz$", p):
                continue
            for r in json.load(gzip.open(p, "rt", encoding="utf-8")).get("bills") or []:
                n += 1
                # (A summary, or "What it does" where the record has none: states/light.py's add_what(), 2026-11-29.)
                s = (r.get("summary") or r.get("what") or "").strip()
                # (Not one that only restates the title: Michigan's LegiScan descriptions, states/light.py's restates().)
                withs += bool(s) and not restates(s, r.get("title"))
                beside += bool(r.get("summary") and r.get("what"))
        if n:
            out[os.path.basename(st_dir)] = (n, withs / n, beside / n)
    return out


def files():
    seen = {}
    for d in DIRS:
        for path in glob.glob(os.path.join(d, "*_*.json")):
            st, s = os.path.basename(path)[:-5].split("_")
            if s.isdigit() and int(s) >= FIRST_FULL and (st, s) not in seen:
                seen[(st, s)] = path
    return sorted(seen.items())


def bills(path):
    st, s = os.path.basename(path)[:-5].split("_")
    d = json.load(open(path))
    c = d["cols"]
    if not c:
        return
    for i in range(len(c[0])):
        title, summ, flags, vers = c[0][i] or "", c[1][i] or "", c[5][i], c[17][i]
        if summ and summ[0] == "\x01":
            summ = title + summ[1:]
        if flags & 512 or flags & 256:  # local bills for one place, placeholder bills: left out, as the site does
            continue
        num = vers[0][0] if vers else "?"
        t = d["texts"].get(re.sub(r"(?<=\d)[A-Z]$", "", num)) or []
        body = " ".join(x for j, x in enumerate(t[:5]) if j in (0, 3, 4) and isinstance(x, str)) if isinstance(t, list) else ""
        yield st, int(s), re.sub(r"(?<=\d)[A-Z]$", "", num), title, summ, body


def one(item):
    """One session file's matches: (state, bills, [(issue, A, B, C, D) per matched bill as (session, number)], titles)."""
    (st, _), path = item
    out, titles, n = [], {}, 0
    rows = list(bills(path))
    # A session whose records keep their summary in "What it does" instead (Illinois's synopses, Virginia's LIS
    # summaries: the published summary is empty) has light records whose summary is that text, cut at 600 characters.
    stand_in = sum(1 for r in rows if r[4]) < 0.2 * len(rows)
    for st, s, num, title, summ, body in rows:
        n += 1
        a = found(st, s, num, f"{title}. {summ}", body)
        b = found(st, s, num, f"{title}. {(body if stand_in else summ)[:600]}")
        c = found(st, s, num, f"{title}. ")
        d = found(st, s, num, f"{title}. {summ[:600]} {body[:600]}")
        if a | b | c | d:
            out.append(((s, num), a, b, c, d))
            titles[(s, num)] = title
    return st, n, out, titles


def found(st, s, num, head, body=""):
    out = set(issues.issues_of(head, body))
    key = f"{st}:{s}:{num}"
    if body:
        out |= set(issues.OVERRIDES.get(key, {}))
    return out - set(issues.EXCLUDE.get(key, {}))


def main():
    share = light_share()
    assert not (WRITE and ASSUME), "--assume is a projection: not written"
    for st in ASSUME:
        if st in share:
            share[st] = (share[st][0], 1.0, share[st][2])
    A, B, C, D = (collections.defaultdict(lambda: collections.defaultdict(set)) for _ in range(4))
    titles = {}
    total = collections.Counter()
    from multiprocessing import Pool
    with Pool() as pool:
        for st, n, out, ts in pool.imap_unordered(one, files()):
            total[st] += n
            for k, a, b, c, d in out:
                for x, sets in ((a, A), (b, B), (c, C), (d, D)):
                    for i in x:
                        sets[i][st].add(k)
                titles[(st,) + k] = ts[k]
    ids = [i["id"] for i in issues.ISSUES]
    name = {i["id"]: i["name"] for i in issues.ISSUES}
    states = sorted(total)
    lit = [st for st in states if st in share]  # states with light history

    def tot(sets, i, sts):
        return sum(len(sets[i][st]) for st in sts)

    def both(X, i, sts):
        return sum(len(A[i][st] & X[i][st]) for st in sts)

    def extra(X, i, sts):
        return sum(len(X[i][st] - A[i][st]) for st in sts)

    def est(i, sts):
        """Bills the light years would keep, by each state's shares of records with "What it does" beside a summary
        (D), with a summary (B) and with neither (C)."""
        return sum(share[st][2] * len(A[i][st] & D[i][st]) + (share[st][1] - share[st][2]) * len(A[i][st] & B[i][st])
                   + (1 - share[st][1]) * len(A[i][st] & C[i][st]) for st in sts)

    pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "-"
    w = print
    nA = sum(tot(A, i, states) for i in ids)
    w(f"# Issue matches in light records: recall measured on 2023-26\n")
    w(f"{sum(total.values()):,} bills ({len(states)} jurisdictions, sessions from {FIRST_FULL} on); "
      f"{nA:,} bill-issue matches as the site makes them (A).\n")
    w("| | matches | recall vs A | not in A |\n|---|---|---|---|")
    w(f"| A (site) | {nA:,} | 100% | |")
    for lab, X in (("B title + summary[:600]", B), ("C title only", C), ("D title + summary[:600] + what[:600]", D)):
        w(f"| {lab} | {sum(tot(X, i, states) for i in ids):,} | {pct(sum(both(X, i, states) for i in ids), nA)} | "
          f"{sum(extra(X, i, states) for i in ids):,} |")
    nAl = sum(tot(A, i, lit) for i in ids)
    e = sum(est(i, lit) for i in ids)
    w(f"\nStates with light history ({len(lit)}): A {nAl:,}; B recall {pct(sum(both(B, i, lit) for i in ids), nAl)}, "
      f"C recall {pct(sum(both(C, i, lit) for i in ids), nAl)}; **estimated recall of their light years, each state "
      f"weighted by its share of light records with a summary: {pct(e, nAl)}**.\n")

    w("## By issue (sorted by C recall; est = estimated recall of the light years)\n")
    w("| issue | A | B recall | C recall | est | B not in A | C not in A |\n|---|---|---|---|---|---|---|")
    rows = sorted(ids, key=lambda i: (both(C, i, states) / tot(A, i, states)) if tot(A, i, states) else 1)
    for i in rows:
        a = tot(A, i, states)
        w(f"| {name[i]} | {a} | {pct(both(B, i, states), a)} | {pct(both(C, i, states), a)} | "
          f"{pct(est(i, lit), tot(A, i, lit))} | {extra(B, i, states)} | {extra(C, i, states)} |")

    w("\n## By state\n")
    w("light: records in the light files, and the share with a summary of their own (not the title again). "
      "Estimated recall weighs B and C by that share.\n")
    w("| state | bills | A | B recall | C recall | light records | with summary | est |\n|---|---|---|---|---|---|---|---|")
    for st in sorted(states, key=lambda st: (st not in share, share.get(st, (0, 0))[1], st)):
        a = sum(len(A[i][st]) for i in ids)
        b = sum(len(A[i][st] & B[i][st]) for i in ids)
        c = sum(len(A[i][st] & C[i][st]) for i in ids)
        n, sh, _ = share.get(st, (0, None, 0))
        es = pct(sum(est(i, [st]) for i in ids), a) if st in share else "(no light files)"
        w(f"| {st} | {total[st]:,} | {a} | {pct(b, a)} | {pct(c, a)} | {n or ''} | {'' if sh is None else f'{100 * sh:.0f}%'} | {es} |")

    w("\n## Worst issue x state (estimated light recall; A of 15 or more)\n")
    combos = []
    for i in ids:
        for st in lit:
            a = len(A[i][st])
            if a >= 15:
                combos.append((est(i, [st]) / a, i, st, a))
    combos.sort()
    misses = {}
    for r, i, st, a in combos[:10]:
        X = C if share[st][1] < 0.5 else B
        lost = sorted(A[i][st] - X[i][st])
        w(f"\n**{name[i]}, {st.upper()}**: {a} bills, estimated {100 * r:.0f}% kept "
          f"({'titles only' if X is C else 'with summaries'}: {len(lost)} missed). For example:")
        for s, num in lost[:4]:
            w(f"- {s} {num}: {titles[(st, s, num)][:140]}")
    for i in ids:
        for st in states:
            for X, lab in ((B, "B"), (C, "C")):
                for s, num in sorted(A[i][st] - X[i][st]):
                    misses.setdefault(f"{st}:{s}:{num}", {}).setdefault(lab, []).append(i)
    with open(os.path.join(DIRS[0], "light_recall.json"), "w") as f:
        json.dump(misses, f)
    if WRITE:
        # For the issue pages (issues_site.py): each issue's estimated recall in the light years ("est"), and its
        # title-only recall (C) in the states whose light files have titles only ("titles"), as fractions; refreshed by
        # hand when the light files or issues.py change.
        tonly = [st for st in lit if share[st][1] < 0.5]
        frac = lambda a, b: round(a / b, 3) if b else None
        out = {"measured": __import__("datetime").date.today().isoformat(),
               "how": "test/issues/light_recall.py --write: of the issue matches in the full records since 2023, the share light records keep",
               "titlesOnly": tonly,
               "all": {"est": frac(sum(est(i, lit) for i in ids), nAl),
                       "titles": frac(sum(both(C, i, tonly) for i in ids), sum(tot(A, i, tonly) for i in ids))},
               "issues": {i: {"est": frac(est(i, lit), tot(A, i, lit)), "titles": frac(both(C, i, tonly), tot(A, i, tonly)),
                              "n": tot(A, i, lit)} for i in ids}}
        with open(OUT, "w") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print(f"wrote {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()

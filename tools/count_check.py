#!/usr/bin/env python3
"""The visit counts against the readership page (the counting audit, 2026-12-30: visits to another session's bills were
counted under its session's page, under the last bill's title; the readership page counted a bill only when opened in a
list; the bills index, How and legislators-list pages sent no count; some steps were sent and shown nowhere).

From GoatCounter's people site (tools/goatcounter.py; GOATCOUNTER_TOKEN, else ~/.goatcounter_token), the last DAYS days:

- each event name the readership page doesn't show: the page is built (tools/readership.py's build()) with that event
  alone, at a count no other number has, and the number looked for; SILENT lists those left off on purpose, and why;
- each page tools/engagement.py's page_kind() can't name (an "Other" labeled with its bare path);
- each page whose counted title is a bill's though its address isn't the bill's (a bill counted under another page);
- visitors' script errors (error/..., tracker.html's countError()) of the last two days.

All are LOOK lines; nothing fails. Run by site-check.yml after the site check. Its log is public (the repository is), so
it names what to fix and prints no counts: the readership page is the owner's, behind her password.
Usage: python3 tools/count_check.py [DAYS]"""
import os, re, sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import goatcounter as G  # noqa: E402
import engagement as E  # noqa: E402
import readership as R  # noqa: E402

# Sent on purpose and not on the readership page (each a pattern and why).
SILENT = [
    (r"^act/", "the steps' older counts: people/<step> and acted/<bill>/<step> since 2026-12-18"),
    (r"^side/(support|oppose)$", "a side picked: people/side and acted/<bill>/side"),
    (r"^action-logged/", "an action logged: people/did"),
    (r"^steps/", "the order of a visit's steps: Where they went next has the visits' paths"),
    (r"^visit/returning$", "returning visitors: unique/... since 2026-12-24"),
    (r"^watchlists/week/", "the Watchlists tile, replaced by Saved something (the owner, 2026-12-29)"),
    (r"^list/opened$", "the same as list/opened/<slug>"),
    (r"^list/followed$", "the same as list/followed/<slug>"),
    (r"^list-opened/", "a bill opened in a list: opened/<st>/<num>"),
    (r"^issue/followed/", "the same as followed-issue/<id>"),
    (r"^issue/starred$", "the same as issue/starred/<page>"),
    (r"^(legislator|governor)/followed$", "the same as followed-person/<st>/<slug>"),
    (r"^legislators/(governor|[A-Z]|[a-z]+)$", "which part of the legislators list: legislators/opened"),
    (r"^home/starred/", "where on the front page a star was clicked: starred/<st>/<num>"),
    (r"^home/your bills/opened$", "Your bills on the front page: your-bills/opened"),
    (r"^home/issue (un)?followed$", "the same as followed-issue/<id>"),
    (r"^home/topic/(party control|searched all bills)$", "the map's own coloring, and a search from the topic picker"),
    (r"^(people|reached)/searched$", "searches: search/used"),
    (r"^nudge/follow/", "the follow prompt, off since 2026-12-23 (the owner)"),
    (r"^nudge/[a-z]+/shown", "a prompt shown: beside its use under Features used"),
    (r"^emails/signed up/(stars|list)$", "the email sign-ups from Your bills and lists: the alerts Worker's own counts"),
    (r"^emails/offer/shown$", "a bill's \"Email me when it moves\" shown: beside its use under Features used"),
    (r"^error/", "visitors' script errors: listed by this check"),
    (r"^unique/(day|week|month)$", "the unique counts before 2026-12-18's one event"),
]
BILL_TITLE = re.compile(r"^(?:[A-Z]{2}|U\.S\.|Chicago|Seattle|Milwaukee) [A-Z][A-Za-z.]{0,7}\s?\d+[A-Z]? \(\d{4}")


def silent(name):
    return next((why for rx, why in SILENT if re.search(rx, name)), None)


def shown_on_page(pages, name, now):
    """Whether the readership page shows this one event."""
    day = now.astimezone(R.TZ).date().isoformat()
    gp = {"rows": pages + [{"id": 0, "path": name, "title": name, "event": True, "count": 7777, "days": {day: 7777}}],
          "landed": {}, "states": {"all": None, "wk": None}, "before": 0, "flows": None}
    lede, body, foot = R.build(gp, {"error": "not read"}, "not read", "not read", now, None)
    return "7,777" in lede + body + foot


def main(a):
    days = int(a[0]) if a else 7
    tok = G.token()
    if not tok:
        print("count_check: no GOATCOUNTER_TOKEN (or ~/.goatcounter_token); skipped")
        return 0
    R.live_title = lambda st, n: ""   # (no bill pages read for titles)
    now = datetime.now(timezone.utc)
    rows = G.hit_rows(days, tok)
    pages = [r for r in rows if not r["event"]]
    events = sorted((r for r in rows if r["event"]), key=lambda r: r["path"])
    recent = {(now - timedelta(days=i)).astimezone(R.TZ).date().isoformat() for i in range(2)}
    look = []
    for r in events:
        name = r["path"]
        if name.startswith("error/"):
            n = sum(c for d, c in (r.get("days") or {}).items() if d in recent)
            if n:
                look.append(f"a visitor's script error in the last two days: {name[6:]}")
            continue
        if silent(name) or shown_on_page(pages, name, now):
            continue
        look.append(f"sent, shown nowhere on the readership page: {name} (a line in readership.py's feats, or SILENT here)")
    for r in pages:
        kind, label, _ = E.page_kind(r["path"])
        if kind == "Other" and label == r["path"]:
            look.append(f"a page engagement.py's page_kind() doesn't name: {r['path']}")
        if "/bill/" not in r["path"] and BILL_TITLE.match(r.get("title") or "") and set(r.get("days") or {}) & recent:
            look.append(f"a bill counted under another page's address: {r['path']} has the title {r['title'][:70]!r} "
                        "(its canonical address isn't the bill's)")
    print(f"Visit counts, the last {days} days: {len(look)} to look at.")
    for x in look:
        print("LOOK counting:", x)
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a") as f:
            f.write(f"\n### Visit counts\nThe last {days} days: {len(look)} to look at.\n"
                    + "".join(f"- {x}\n" for x in look))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

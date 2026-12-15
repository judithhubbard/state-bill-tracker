#!/usr/bin/env python3
"""Which law notes are due for a recheck (states/<st>/law_notes.json, notes/law-notes.md), soonest first.

Each note's "recheck" says how often: "weekly" (a ruling is expected soon, a hearing is near, a short-term order is in
place, or the law takes effect within a month), "monthly" (a case is open with no near date) or "quarterly" (settled:
struck down with no appeal, a permanent order, repealed). A note is due that long after its "checked" day, or on its
"next_date" (a hearing or argument) if that comes first. "waiting_for" says what to look for.

Usage: python3 states/law_notes_due.py [--all] [--today YYYY-MM-DD]
"""
import datetime, glob, json, os, sys

DAYS = {"weekly": 7, "monthly": 30, "quarterly": 91}
HERE = os.path.dirname(os.path.abspath(__file__))


def rows(today):
    out = []
    for p in sorted(glob.glob(os.path.join(HERE, "*", "law_notes.json"))):
        st = os.path.basename(os.path.dirname(p))
        for k, v in json.load(open(p)).items():
            every = v.get("recheck") or "monthly"
            due = datetime.date.fromisoformat(v.get("checked") or "2000-01-01") + datetime.timedelta(days=DAYS.get(every, 30))
            if v.get("next_date"):
                due = min(due, datetime.date.fromisoformat(v["next_date"]))
            out.append((due, st, k, every, v.get("waiting_for", ""), v.get("words", "")))
    return sorted(out)


def main():
    args = sys.argv[1:]
    today = datetime.date.fromisoformat(args[args.index("--today") + 1]) if "--today" in args else datetime.date.today()
    shown = [r for r in rows(today) if "--all" in args or r[0] <= today]
    for due, st, k, every, waiting, words in shown:
        print(f"{due}  {st.upper()} {k:<14} {every:<9} {waiting or words}")
    print(f"{len(shown)} due by {today}" if "--all" not in args else f"{len(shown)} notes")


if __name__ == "__main__":
    main()
